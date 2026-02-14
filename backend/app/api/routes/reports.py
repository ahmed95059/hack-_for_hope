import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_request_meta
from app.core.config import get_settings
from app.core.crypto import decrypt_text, encrypt_text
from app.db.session import get_db
from app.models.ai import AnonymizationEvent
from app.models.enums import FormTypeEnum, ReportStatusEnum, RoleEnum, SLAStatusEnum, SLAPhaseEnum
from app.models.form import ActionPlan, FinalReport, ReportForm
from app.models.notification import Notification
from app.models.report import Assignment, Report, ReportIteration
from app.models.user import User
from app.schemas.common import MessageResponse
from app.schemas.report import (
    AIGenerateRequest,
    ActionPlanCreateRequest,
    AnonymizeRequest,
    AssignRequest,
    FinalReportCreateRequest,
    FormCreateRequest,
    ReportCreate,
    ReportDetailOut,
    ReportOut,
    TriageRequest,
    UpdateStatusRequest,
)
from app.services.audit import log_event
from app.services.notifications import create_notification
from app.services.rbac import enforce_report_scope, require_action
from app.services.workflow import ensure_transition
from app.tasks.producer import enqueue_anonymize_report, enqueue_generate_ai_report


router = APIRouter()
settings = get_settings()


def _generate_child_code() -> str:
    now = datetime.now(timezone.utc)
    return f"ENF-{now.strftime('%Y%m%d%H%M%S')}-{secrets.randbelow(1000):03d}"


def _can_view_reporter_identity(report: Report, viewer: User) -> bool:
    if not report.is_anonymous:
        return True
    if viewer.id == report.created_by:
        return True
    return viewer.role in {RoleEnum.SAFEGUARDING, RoleEnum.NATIONAL}


def _to_report_out(report: Report, viewer: User) -> ReportOut:
    out = ReportOut.model_validate(report)
    if not _can_view_reporter_identity(report, viewer):
        out.created_by = None
    return out


def _to_report_detail_out(report: Report, viewer: User) -> ReportDetailOut:
    detail = ReportDetailOut.model_validate(report)
    if not _can_view_reporter_identity(report, viewer):
        detail.created_by = None
    detail.description = decrypt_text(report.description_encrypted)
    detail.abuser_first_name = decrypt_text(report.abuser_first_name_encrypted) if report.abuser_first_name_encrypted else ""
    detail.abuser_last_name = decrypt_text(report.abuser_last_name_encrypted) if report.abuser_last_name_encrypted else ""
    detail.child_first_name = decrypt_text(report.child_first_name_encrypted) if report.child_first_name_encrypted else ""
    detail.child_last_name = decrypt_text(report.child_last_name_encrypted) if report.child_last_name_encrypted else ""
    return detail


@router.post("", response_model=ReportOut, status_code=status.HTTP_201_CREATED)
def create_report(
    payload: ReportCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_action(current_user, "report:create")

    if current_user.village_id is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Utilisateur sans village")

    report = Report(
        created_by=current_user.id,
        village_id=current_user.village_id,
        is_anonymous=payload.is_anonymous,
        program_name=payload.program_name,
        abuser_first_name_encrypted=encrypt_text(payload.abuser_first_name),
        abuser_last_name_encrypted=encrypt_text(payload.abuser_last_name),
        child_first_name_encrypted=encrypt_text(payload.child_first_name),
        child_last_name_encrypted=encrypt_text(payload.child_last_name),
        incident_type=payload.incident_type,
        urgency=payload.urgency,
        description_encrypted=encrypt_text(payload.description),
        child_pseudo_code=payload.child_pseudo_code or _generate_child_code(),
        status=ReportStatusEnum.SUBMITTED,
    )
    db.add(report)
    db.flush()

    iteration = ReportIteration(
        report_id=report.id,
        iteration_no=1,
        sla_phase=SLAPhaseEnum.PHASE_24H,
        sla_due_at=datetime.now(timezone.utc) + timedelta(hours=settings.sla_24_hours),
        sla_status=SLAStatusEnum.ACTIVE,
    )
    db.add(iteration)

    meta = get_request_meta(request)
    log_event(
        db,
        actor_user_id=current_user.id,
        action="REPORT_CREATED",
        entity_type="Report",
        entity_id=str(report.id),
        after_state={"status": report.status.value, "urgency": report.urgency.value},
        **meta,
    )

    recipients = (
        db.query(User)
        .filter(
            User.village_id == current_user.village_id,
            User.role.in_(
                [RoleEnum.SAFEGUARDING, RoleEnum.RESPONSABLE_SOCIAL, RoleEnum.PSYCHOLOGUE, RoleEnum.DIRECTEUR_VILLAGE]
            ),
            User.is_active.is_(True),
        )
        .all()
    )
    for recipient in recipients:
        create_notification(
            db,
            user_id=recipient.id,
            notif_type="NEW_REPORT",
            payload={"report_id": report.id, "status": report.status.value},
        )

    db.commit()
    db.refresh(report)
    return _to_report_out(report, current_user)


@router.get("", response_model=list[ReportOut])
def list_reports(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_action(current_user, "report:view")

    query = db.query(Report)
    if current_user.role != RoleEnum.NATIONAL:
        if current_user.role == RoleEnum.DECLARANT:
            query = query.filter(Report.created_by == current_user.id)
        else:
            query = query.filter(Report.village_id == current_user.village_id)
    reports = query.order_by(Report.created_at.desc()).all()
    return [_to_report_out(report, current_user) for report in reports]


@router.get("/{report_id}", response_model=ReportDetailOut)
def get_report(
    report_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_action(current_user, "report:view")
    report = db.get(Report, report_id)
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Signalement introuvable")
    enforce_report_scope(current_user, report)

    return _to_report_detail_out(report, current_user)


@router.post("/{report_id}/triage", response_model=ReportOut)
def triage_report(
    report_id: int,
    payload: TriageRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_action(current_user, "report:triage")
    report = db.get(Report, report_id)
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Signalement introuvable")
    enforce_report_scope(current_user, report)

    before = {"status": report.status.value, "triage_category": report.triage_category.value if report.triage_category else None}

    report.triage_category = payload.triage_category
    if report.status == ReportStatusEnum.SUBMITTED:
        report.status = ReportStatusEnum.TRIAGED

    meta = get_request_meta(request)
    log_event(
        db,
        actor_user_id=current_user.id,
        action="REPORT_TRIAGED",
        entity_type="Report",
        entity_id=str(report.id),
        before_state=before,
        after_state={"status": report.status.value, "triage_category": report.triage_category.value},
        **meta,
    )
    db.commit()
    db.refresh(report)
    return _to_report_out(report, current_user)


@router.post("/{report_id}/assign", response_model=MessageResponse)
def assign_report(
    report_id: int,
    payload: AssignRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_action(current_user, "report:assign")
    report = db.get(Report, report_id)
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Signalement introuvable")
    enforce_report_scope(current_user, report)

    assignee = db.get(User, payload.assignee_user_id)
    if not assignee or not assignee.is_active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Assigne invalide")
    if assignee.village_id != report.village_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Assigne hors scope village")

    db.add(
        Assignment(
            report_id=report.id,
            assignee_user_id=assignee.id,
            assigned_by_user_id=current_user.id,
        )
    )

    if report.status in {ReportStatusEnum.SUBMITTED, ReportStatusEnum.TRIAGED}:
        report.status = ReportStatusEnum.ASSIGNED

    active_24 = (
        db.query(ReportIteration)
        .filter(
            ReportIteration.report_id == report.id,
            ReportIteration.sla_phase == SLAPhaseEnum.PHASE_24H,
            ReportIteration.sla_status == SLAStatusEnum.ACTIVE,
        )
        .order_by(ReportIteration.iteration_no.desc())
        .first()
    )
    if active_24:
        active_24.sla_status = SLAStatusEnum.MET

    has_active_12 = (
        db.query(ReportIteration)
        .filter(
            ReportIteration.report_id == report.id,
            ReportIteration.sla_phase == SLAPhaseEnum.PHASE_12H,
            ReportIteration.sla_status == SLAStatusEnum.ACTIVE,
        )
        .first()
    )
    if not has_active_12:
        max_iter = db.query(ReportIteration).filter(ReportIteration.report_id == report.id).count()
        db.add(
            ReportIteration(
                report_id=report.id,
                iteration_no=max_iter + 1,
                sla_phase=SLAPhaseEnum.PHASE_12H,
                sla_due_at=datetime.now(timezone.utc) + timedelta(hours=settings.sla_12_hours),
                sla_status=SLAStatusEnum.ACTIVE,
            )
        )

    create_notification(
        db,
        user_id=assignee.id,
        notif_type="REPORT_ASSIGNED",
        payload={"report_id": report.id, "status": report.status.value},
    )

    meta = get_request_meta(request)
    log_event(
        db,
        actor_user_id=current_user.id,
        action="REPORT_ASSIGNED",
        entity_type="Report",
        entity_id=str(report.id),
        after_state={"assignee_user_id": assignee.id, "status": report.status.value},
        **meta,
    )

    db.commit()
    return MessageResponse(message="Assignation effectuee")


@router.patch("/{report_id}/status", response_model=ReportOut)
def update_report_status(
    report_id: int,
    payload: UpdateStatusRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_action(current_user, "report:update_status")
    report = db.get(Report, report_id)
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Signalement introuvable")
    enforce_report_scope(current_user, report)

    ensure_transition(report.status, payload.status, current_user)
    before = {"status": report.status.value}
    report.status = payload.status

    meta = get_request_meta(request)
    log_event(
        db,
        actor_user_id=current_user.id,
        action="REPORT_STATUS_UPDATED",
        entity_type="Report",
        entity_id=str(report.id),
        before_state=before,
        after_state={"status": report.status.value, "note": payload.note},
        **meta,
    )

    db.commit()
    db.refresh(report)
    return _to_report_out(report, current_user)


@router.post("/{report_id}/forms", response_model=MessageResponse)
def create_form(
    report_id: int,
    payload: FormCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_action(current_user, "form:create")
    report = db.get(Report, report_id)
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Signalement introuvable")
    enforce_report_scope(current_user, report)

    last_form = (
        db.query(ReportForm)
        .filter(ReportForm.report_id == report.id, ReportForm.form_type == payload.form_type)
        .order_by(ReportForm.version.desc())
        .first()
    )
    version = 1 if not last_form else last_form.version + 1

    form = ReportForm(
        report_id=report.id,
        form_type=payload.form_type,
        payload=payload.payload,
        version=version,
        author_user_id=current_user.id,
    )
    db.add(form)

    if payload.form_type in {FormTypeEnum.INITIAL, FormTypeEnum.DPE}:
        active_12 = (
            db.query(ReportIteration)
            .filter(
                ReportIteration.report_id == report.id,
                ReportIteration.sla_phase == SLAPhaseEnum.PHASE_12H,
                ReportIteration.sla_status == SLAStatusEnum.ACTIVE,
            )
            .first()
        )
        if active_12:
            active_12.sla_status = SLAStatusEnum.MET

    meta = get_request_meta(request)
    log_event(
        db,
        actor_user_id=current_user.id,
        action="FORM_CREATED",
        entity_type="ReportForm",
        entity_id=str(report.id),
        after_state={"form_type": payload.form_type.value, "version": version},
        **meta,
    )

    db.commit()
    return MessageResponse(message="Fiche enregistree")


@router.post("/{report_id}/action-plan", response_model=MessageResponse)
def create_action_plan(
    report_id: int,
    payload: ActionPlanCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_action(current_user, "action_plan:create")
    report = db.get(Report, report_id)
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Signalement introuvable")
    enforce_report_scope(current_user, report)

    db.add(ActionPlan(report_id=report.id, payload=payload.payload, director_user_id=current_user.id))

    meta = get_request_meta(request)
    log_event(
        db,
        actor_user_id=current_user.id,
        action="ACTION_PLAN_CREATED",
        entity_type="ActionPlan",
        entity_id=str(report.id),
        after_state={"created": True},
        **meta,
    )
    db.commit()
    return MessageResponse(message="Plan d'action cree")


@router.post("/{report_id}/final", response_model=MessageResponse)
def create_final_report(
    report_id: int,
    payload: FinalReportCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_action(current_user, "final_report:create")
    report = db.get(Report, report_id)
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Signalement introuvable")
    if current_user.role != RoleEnum.NATIONAL:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Action reservee au national")

    db.add(FinalReport(report_id=report.id, payload=payload.payload, national_user_id=current_user.id))
    report.status = ReportStatusEnum.CLOSED

    meta = get_request_meta(request)
    log_event(
        db,
        actor_user_id=current_user.id,
        action="FINAL_REPORT_CREATED",
        entity_type="FinalReport",
        entity_id=str(report.id),
        after_state={"status": report.status.value},
        **meta,
    )
    db.commit()
    return MessageResponse(message="Rapport final national enregistre")


@router.post("/{report_id}/anonymize", response_model=MessageResponse)
def anonymize_report(
    report_id: int,
    payload: AnonymizeRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_action(current_user, "ai:anonymize")
    report = db.get(Report, report_id)
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Signalement introuvable")
    enforce_report_scope(current_user, report)

    db.add(
        AnonymizationEvent(
            report_id=report.id,
            actor_user_id=current_user.id,
            redacted_fields={"description": True, "media": True},
            notes=payload.notes,
        )
    )

    enqueue_anonymize_report(report.id)

    meta = get_request_meta(request)
    log_event(
        db,
        actor_user_id=current_user.id,
        action="ANONYMIZATION_TRIGGERED",
        entity_type="Report",
        entity_id=str(report.id),
        after_state={"queued": True},
        **meta,
    )

    db.commit()
    return MessageResponse(message="Pipeline d'anonymisation lance")


@router.post("/{report_id}/ai-generate", response_model=MessageResponse)
def ai_generate(
    report_id: int,
    payload: AIGenerateRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_action(current_user, "ai:generate")
    report = db.get(Report, report_id)
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Signalement introuvable")
    enforce_report_scope(current_user, report)

    enqueue_generate_ai_report(report.id, payload.model_name)

    meta = get_request_meta(request)
    log_event(
        db,
        actor_user_id=current_user.id,
        action="AI_REPORT_GENERATION_TRIGGERED",
        entity_type="Report",
        entity_id=str(report.id),
        after_state={"model": payload.model_name},
        **meta,
    )

    db.commit()
    return MessageResponse(message="Generation IA lancee, validation humaine requise")


@router.get("/{report_id}/timeline", response_model=list[dict])
def get_report_timeline(
    report_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    report = db.get(Report, report_id)
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Signalement introuvable")
    enforce_report_scope(current_user, report)

    events = (
        db.query(Notification)
        .filter(Notification.payload.contains({"report_id": report_id}))
        .order_by(Notification.created_at.desc())
        .all()
    )
    return [
        {
            "id": event.id,
            "type": event.notif_type,
            "payload": event.payload,
            "created_at": event.created_at.isoformat(),
        }
        for event in events
    ]
