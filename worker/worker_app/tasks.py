import hashlib
import os
from datetime import datetime, timedelta, timezone
from io import BytesIO

import clamd
from minio import Minio
from sqlalchemy import func

from app.core.config import get_settings
from app.core.crypto import decrypt_text, encrypt_text
from app.db.session import SessionLocal
from app.models.ai import AIReport
from app.models.attachment import Attachment
from app.models.enums import AttachmentStatusEnum, RoleEnum, SLAStatusEnum, SLAPhaseEnum
from app.models.notification import Notification
from app.models.report import Report, ReportIteration
from app.models.user import User
from app.services.audit import log_event
from app.services.storage import get_minio_client
from worker_app.celery_app import celery_app
from worker_app.services.redaction import (
    is_media_supported,
    make_redacted_key,
    redact_media_file,
    redact_text,
)
from worker_app.services.scoring import compute_severity, priority_label, suggested_actions


settings = get_settings()


def _clamav_client():
    return clamd.ClamdNetworkSocket(host=settings.clamav_host, port=settings.clamav_port)


def _sha256(data: bytes) -> str:
    h = hashlib.sha256()
    h.update(data)
    return h.hexdigest()


def _fetch_object_bytes(client: Minio, object_key: str) -> bytes:
    response = client.get_object(settings.minio_bucket, object_key)
    try:
        return response.read()
    finally:
        response.close()
        response.release_conn()


def _put_object_bytes(client: Minio, object_key: str, payload: bytes, mime_type: str) -> None:
    client.put_object(
        settings.minio_bucket,
        object_key,
        data=BytesIO(payload),
        length=len(payload),
        content_type=mime_type,
    )


@celery_app.task(name="worker.tasks.scan_attachment")
def scan_attachment(attachment_id: int):
    db = SessionLocal()
    client = get_minio_client()
    clam = _clamav_client()
    try:
        attachment = db.get(Attachment, attachment_id)
        if not attachment:
            return

        raw = _fetch_object_bytes(client, attachment.object_key)
        scan_result = clam.instream(BytesIO(raw))
        result_text = str(scan_result)

        if "FOUND" in result_text.upper():
            attachment.status = AttachmentStatusEnum.QUARANTINED
        else:
            attachment.status = AttachmentStatusEnum.CLEAN
            attachment.sha256 = _sha256(raw)
            if attachment.mime_type.startswith("image/") or attachment.mime_type.startswith("video/"):
                attachment.status = AttachmentStatusEnum.REDACTION_REQUIRED

        log_event(
            db,
            actor_user_id=None,
            action="ATTACHMENT_SCANNED",
            entity_type="Attachment",
            entity_id=str(attachment.id),
            after_state={"status": attachment.status.value, "scan_result": result_text[:200]},
            user_agent="worker",
        )
        db.commit()
    finally:
        db.close()


@celery_app.task(name="worker.tasks.anonymize_report")
def anonymize_report(report_id: int):
    db = SessionLocal()
    client = get_minio_client()
    try:
        report = db.get(Report, report_id)
        if not report:
            return

        attachments = db.query(Attachment).filter(Attachment.report_id == report_id).all()
        for attachment in attachments:
            if attachment.status not in {AttachmentStatusEnum.CLEAN, AttachmentStatusEnum.REDACTION_REQUIRED}:
                continue
            if not is_media_supported(attachment.mime_type):
                continue

            original = _fetch_object_bytes(client, attachment.object_key)
            suffix = os.path.splitext(attachment.object_key)[1] or ".bin"
            try:
                redacted = redact_media_file(original, suffix)
            except Exception as exc:  # noqa: BLE001
                attachment.status = AttachmentStatusEnum.REDACTION_REQUIRED
                log_event(
                    db,
                    actor_user_id=None,
                    action="MEDIA_REDACTION_FAILED",
                    entity_type="Attachment",
                    entity_id=str(attachment.id),
                    after_state={"error": str(exc)[:300]},
                    user_agent="worker",
                )
                continue

            redacted_key = make_redacted_key(attachment.object_key)
            _put_object_bytes(client, redacted_key, redacted, attachment.mime_type)
            attachment.redacted_object_key = redacted_key
            attachment.status = AttachmentStatusEnum.REDACTED_DONE

        log_event(
            db,
            actor_user_id=None,
            action="REPORT_ANONYMIZED",
            entity_type="Report",
            entity_id=str(report.id),
            after_state={"media_processed": True},
            user_agent="worker",
        )
        db.commit()
    finally:
        db.close()


@celery_app.task(name="worker.tasks.generate_ai_report")
def generate_ai_report(report_id: int, model_name: str = "rules+template-v1"):
    db = SessionLocal()
    try:
        report = db.get(Report, report_id)
        if not report:
            return

        redacted = redact_text(decrypt_text(report.description_encrypted), report.child_pseudo_code)

        historical_count = (
            db.query(func.count(Report.id))
            .filter(
                Report.child_pseudo_code == report.child_pseudo_code,
                Report.id != report.id,
                Report.village_id == report.village_id,
            )
            .scalar()
            or 0
        )

        score = compute_severity(report.incident_type, report.urgency, redacted, historical_count)
        report.severity_score = score

        output_payload = {
            "priority": priority_label(score),
            "severity_score": score,
            "summary": redacted[:1200],
            "suggested_actions": suggested_actions(score),
            "human_validation_required": True,
        }

        db.add(
            AIReport(
                report_id=report.id,
                generated_by_user_id=report.created_by,
                model_name=model_name,
                input_snapshot={
                    "incident_type": report.incident_type,
                    "urgency": report.urgency.value,
                    "historical_count": historical_count,
                },
                output_payload=output_payload,
                human_validated=False,
            )
        )

        stakeholders = (
            db.query(User)
            .filter(
                User.village_id == report.village_id,
                User.role.in_([RoleEnum.SAFEGUARDING, RoleEnum.DIRECTEUR_VILLAGE]),
            )
            .all()
        )
        for user in stakeholders:
            db.add(
                Notification(
                    user_id=user.id,
                    notif_type="AI_REPORT_READY",
                    payload={"report_id": report.id, "priority": output_payload["priority"]},
                )
            )

        log_event(
            db,
            actor_user_id=None,
            action="AI_REPORT_GENERATED",
            entity_type="Report",
            entity_id=str(report.id),
            after_state={"severity_score": score, "priority": output_payload["priority"]},
            user_agent="worker",
        )
        db.commit()
    finally:
        db.close()


@celery_app.task(name="worker.tasks.enforce_sla")
def enforce_sla():
    db = SessionLocal()
    try:
        now = datetime.now(timezone.utc)
        active_iterations = (
            db.query(ReportIteration)
            .filter(ReportIteration.sla_status == SLAStatusEnum.ACTIVE, ReportIteration.sla_due_at < now)
            .all()
        )

        for it in active_iterations:
            report = db.get(Report, it.report_id)
            if not report:
                continue

            it.sla_status = SLAStatusEnum.BREACHED

            stakeholders = (
                db.query(User)
                .filter(
                    User.village_id == report.village_id,
                    User.role.in_([RoleEnum.SAFEGUARDING, RoleEnum.DIRECTEUR_VILLAGE, RoleEnum.RESPONSABLE_SOCIAL]),
                )
                .all()
            )
            for user in stakeholders:
                db.add(
                    Notification(
                        user_id=user.id,
                        notif_type="SLA_BREACHED",
                        payload={"report_id": report.id, "phase": it.sla_phase.value},
                    )
                )

            if it.sla_phase == SLAPhaseEnum.PHASE_24H:
                already_active_12 = (
                    db.query(ReportIteration)
                    .filter(
                        ReportIteration.report_id == report.id,
                        ReportIteration.sla_phase == SLAPhaseEnum.PHASE_12H,
                        ReportIteration.sla_status == SLAStatusEnum.ACTIVE,
                    )
                    .first()
                )
                if not already_active_12:
                    max_iter = (
                        db.query(func.max(ReportIteration.iteration_no)).filter(ReportIteration.report_id == report.id).scalar()
                        or 1
                    )
                    db.add(
                        ReportIteration(
                            report_id=report.id,
                            iteration_no=max_iter + 1,
                            sla_phase=SLAPhaseEnum.PHASE_12H,
                            sla_due_at=now + timedelta(hours=settings.sla_12_hours),
                            sla_status=SLAStatusEnum.ACTIVE,
                            note="Auto-created after 24h SLA breach",
                        )
                    )

            log_event(
                db,
                actor_user_id=None,
                action="SLA_BREACHED",
                entity_type="ReportIteration",
                entity_id=str(it.id),
                after_state={"report_id": report.id, "phase": it.sla_phase.value},
                user_agent="worker",
            )

        db.commit()
    finally:
        db.close()
