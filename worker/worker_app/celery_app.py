from celery import Celery
from celery.signals import worker_process_init

from app.core.config import get_settings
from app.db.base import Base
from app.db.bootstrap import apply_schema_patches
from app.db.session import engine
from app.services.storage import ensure_bucket_exists


settings = get_settings()

celery_app = Celery("sos_worker", broker=settings.redis_url, backend=settings.redis_url)
celery_app.conf.timezone = "UTC"
celery_app.conf.beat_schedule = {
    "enforce-sla-every-5-min": {
        "task": "worker.tasks.enforce_sla",
        "schedule": 300.0,
    }
}


@worker_process_init.connect
def init_worker(**_: object) -> None:
    Base.metadata.create_all(bind=engine)
    apply_schema_patches()
    ensure_bucket_exists()
