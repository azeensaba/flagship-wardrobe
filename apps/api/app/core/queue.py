from celery import Celery
from .config import get_settings
settings=get_settings();queue=Celery("wardrobe-client",broker=settings.redis_url,backend=settings.redis_url)
