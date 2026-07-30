from celery import Celery
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.core.telemetry import configure_telemetry
settings=get_settings();configure_logging(settings.log_level);configure_telemetry(None,"wardrobe-worker",settings.otel_exporter_otlp_endpoint);celery_app=Celery("wardrobe",broker=settings.redis_url,backend=settings.redis_url,include=["worker.wardrobe_worker.tasks"]);celery_app.conf.update(task_track_started=True,task_acks_late=True,worker_prefetch_multiplier=1,task_serializer="json",result_serializer="json",accept_content=["json"],timezone="UTC",enable_utc=True)
