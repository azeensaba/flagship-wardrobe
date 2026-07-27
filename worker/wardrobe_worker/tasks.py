import asyncio
from datetime import UTC,datetime
from uuid import UUID
from sqlalchemy import select
from app.core.db import SessionLocal
from app.media.storage import storage
from app.recommendations.ai import PROMPT_VERSION,VisionClient
from app.recommendations.models import BackgroundJob,Recommendation
from .celery_app import celery_app
async def _run_recommendation(job_id:UUID)->None:
    async with SessionLocal() as db:
        job=await db.get(BackgroundJob,job_id)
        if not job or job.status=="completed":return
        job.status="processing";job.started_at=datetime.now(UTC);job.attempts+=1;await db.commit()
        recommendation=await db.get(Recommendation,UUID(str(job.payload["recommendation_id"])))
        try:
            image=storage().download(str(job.payload["object_key"]));result,latency=VisionClient().reinvent(image,str(job.payload["content_type"]),str(job.payload["target_style"]));data=result.model_dump(mode="json");job.status="completed";job.result=data;job.finished_at=datetime.now(UTC);recommendation.status="completed";recommendation.structured_response=data;recommendation.latency_ms=latency;recommendation.prompt_version=PROMPT_VERSION;recommendation.completed_at=datetime.now(UTC);await db.commit()
        except Exception as exc:
            job.status="failed";job.error=str(exc)[:2000];recommendation.status="failed";recommendation.failure_information=str(exc)[:2000];await db.commit();raise
@celery_app.task(name="wardrobe.recommend")
def recommend(job_id:str)->None:asyncio.run(_run_recommendation(UUID(job_id)))
