from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_request_meta
from app.core.limiter import limiter
from app.db.session import get_db
from app.models.attachment import Attachment
from app.models.enums import AttachmentStatusEnum
from app.models.report import Report
from app.models.user import User
from app.schemas.attachment import (
    DownloadResponse,
    MarkUploadedResponse,
    PresignUploadRequest,
    PresignUploadResponse,
)
from app.services.audit import log_event
from app.services.rbac import enforce_report_scope, require_action
from app.services.storage import (
    InvalidMimeTypeError,
    build_object_key,
    ensure_allowed_mime,
    get_presigned_get_url,
    get_presigned_put_url,
)
from app.tasks.producer import enqueue_scan_attachment


router = APIRouter()


@router.post("/presign", response_model=PresignUploadResponse)
@limiter.limit("20/minute")
def presign_upload(
    payload: PresignUploadRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_action(current_user, "attachment:upload")

    report = db.get(Report, payload.report_id)
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Signalement introuvable")
    enforce_report_scope(current_user, report)

    try:
        ensure_allowed_mime(payload.mime_type)
    except InvalidMimeTypeError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    object_key = build_object_key(report.id, payload.filename)
    upload_url = get_presigned_put_url(object_key)

    attachment = Attachment(
        report_id=report.id,
        object_key=object_key,
        mime_type=payload.mime_type,
        size_bytes=payload.size_bytes,
        status=AttachmentStatusEnum.PENDING_UPLOAD,
        uploaded_by_user_id=current_user.id,
    )
    db.add(attachment)

    meta = get_request_meta(request)
    log_event(
        db,
        actor_user_id=current_user.id,
        action="ATTACHMENT_PRESIGNED",
        entity_type="Attachment",
        entity_id=object_key,
        after_state={"report_id": report.id, "mime_type": payload.mime_type},
        **meta,
    )

    db.commit()
    db.refresh(attachment)
    return PresignUploadResponse(attachment_id=attachment.id, object_key=object_key, upload_url=upload_url)


@router.post("/{attachment_id}/mark-uploaded", response_model=MarkUploadedResponse)
def mark_uploaded(
    attachment_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_action(current_user, "attachment:upload")
    attachment = db.get(Attachment, attachment_id)
    if not attachment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Piece jointe introuvable")

    report = db.get(Report, attachment.report_id)
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Signalement introuvable")
    enforce_report_scope(current_user, report)

    if attachment.status != AttachmentStatusEnum.PENDING_UPLOAD:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Etat upload invalide")

    attachment.status = AttachmentStatusEnum.PENDING_SCAN
    enqueue_scan_attachment(attachment.id)

    meta = get_request_meta(request)
    log_event(
        db,
        actor_user_id=current_user.id,
        action="ATTACHMENT_UPLOADED",
        entity_type="Attachment",
        entity_id=str(attachment.id),
        after_state={"status": attachment.status.value},
        **meta,
    )

    db.commit()
    return MarkUploadedResponse(attachment_id=attachment.id, status=attachment.status)


@router.get("/{attachment_id}/download", response_model=DownloadResponse)
def download_attachment(
    attachment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_action(current_user, "attachment:download")
    attachment = db.get(Attachment, attachment_id)
    if not attachment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Piece jointe introuvable")

    report = db.get(Report, attachment.report_id)
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Signalement introuvable")
    enforce_report_scope(current_user, report)

    if attachment.status in {AttachmentStatusEnum.QUARANTINED, AttachmentStatusEnum.PENDING_SCAN}:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Fichier non disponible")

    object_key = attachment.redacted_object_key or attachment.object_key
    url = get_presigned_get_url(object_key)
    return DownloadResponse(download_url=url)
