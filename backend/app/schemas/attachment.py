from pydantic import BaseModel, Field

from app.models.enums import AttachmentStatusEnum


class PresignUploadRequest(BaseModel):
    report_id: int
    filename: str = Field(min_length=3, max_length=255)
    mime_type: str = Field(min_length=3, max_length=128)
    size_bytes: int = Field(gt=0, le=25 * 1024 * 1024)


class PresignUploadResponse(BaseModel):
    attachment_id: int
    object_key: str
    upload_url: str
    expires_in_seconds: int = 600


class MarkUploadedResponse(BaseModel):
    attachment_id: int
    status: AttachmentStatusEnum


class DownloadResponse(BaseModel):
    download_url: str
    expires_in_seconds: int = 120
