import os
import uuid
from datetime import timedelta

from minio import Minio
from minio.error import S3Error

from app.core.config import get_settings


settings = get_settings()

ALLOWED_MIME_TYPES = {
    "image/jpeg",
    "image/png",
    "image/webp",
    "application/pdf",
    "video/mp4",
    "video/webm",
    "audio/mpeg",
    "audio/wav",
    "audio/webm",
}


class InvalidMimeTypeError(Exception):
    pass


def ensure_allowed_mime(mime_type: str) -> None:
    if mime_type not in ALLOWED_MIME_TYPES:
        raise InvalidMimeTypeError(f"Mime type non supporte: {mime_type}")


def get_minio_client() -> Minio:
    return Minio(
        settings.minio_endpoint,
        access_key=settings.minio_access_key,
        secret_key=settings.minio_secret_key,
        secure=settings.minio_secure,
    )


def ensure_bucket_exists() -> None:
    client = get_minio_client()
    found = client.bucket_exists(settings.minio_bucket)
    if not found:
        client.make_bucket(settings.minio_bucket)


def build_object_key(report_id: int, filename: str) -> str:
    ext = os.path.splitext(filename)[1].lower()
    return f"reports/{report_id}/{uuid.uuid4().hex}{ext}"


def get_presigned_put_url(object_key: str, expires_seconds: int = 600) -> str:
    client = get_minio_client()
    return client.get_presigned_url(
        method="PUT",
        bucket_name=settings.minio_bucket,
        object_name=object_key,
        expires=timedelta(seconds=expires_seconds),
    )


def get_presigned_get_url(object_key: str, expires_seconds: int = 120) -> str:
    client = get_minio_client()
    try:
        client.stat_object(settings.minio_bucket, object_key)
    except S3Error as exc:
        raise FileNotFoundError(object_key) from exc
    return client.get_presigned_url(
        method="GET",
        bucket_name=settings.minio_bucket,
        object_name=object_key,
        expires=timedelta(seconds=expires_seconds),
    )
