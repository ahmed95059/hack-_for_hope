from celery import Celery

from app.core.config import get_settings


settings = get_settings()
celery_app = Celery("sos_worker", broker=settings.redis_url, backend=settings.redis_url)


def enqueue_scan_attachment(attachment_id: int) -> None:
    celery_app.send_task("worker.tasks.scan_attachment", args=[attachment_id])


def enqueue_anonymize_report(report_id: int) -> None:
    celery_app.send_task("worker.tasks.anonymize_report", args=[report_id])


def enqueue_generate_ai_report(report_id: int, model_name: str) -> None:
    celery_app.send_task("worker.tasks.generate_ai_report", args=[report_id, model_name])
