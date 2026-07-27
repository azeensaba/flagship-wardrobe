import asyncio
from datetime import UTC,datetime
from uuid import UUID
from app.core.db import SessionLocal
from app.media.storage import storage
from app.recommendations.ai import PROMPT_VERSION,VisionClient
from app.recommendations.models import BackgroundJob,Recommendation
from .celery_app import celery_app
async def _run_recommendation(job_id:UUID)->None:
    async with SessionLocal() as db:
        job=await db.get(BackgroundJob,job_id)
        if not job or job.status=="completed":return
        job.status="processing";job.started_at=job.started_at or datetime.now(UTC);job.attempts+=1;job.error=None;await db.commit();recommendation=await db.get(Recommendation,UUID(str(job.payload["recommendation_id"])))
        try:
            image=storage().download(str(job.payload["object_key"]));result,latency=VisionClient().reinvent(image,str(job.payload["content_type"]),str(job.payload["target_style"]));data=result.model_dump(mode="json");job.status="completed";job.result=data;job.finished_at=datetime.now(UTC);recommendation.status="completed";recommendation.structured_response=data;recommendation.latency_ms=latency;recommendation.prompt_version=PROMPT_VERSION;recommendation.completed_at=datetime.now(UTC);await db.commit()
        except Exception as exc:
            job.status="retrying";job.error=str(exc)[:2000];recommendation.status="processing";recommendation.failure_information=str(exc)[:2000];await db.commit();raise
async def _mark_final_failure(job_id:UUID,error:Exception)->None:
    async with SessionLocal() as db:
        job=await db.get(BackgroundJob,job_id)
        if not job:return
        job.status="failed";job.error=str(error)[:2000];job.finished_at=datetime.now(UTC)
        recommendation=await db.get(Recommendation,UUID(str(job.payload["recommendation_id"])))
        if recommendation:
            recommendation.status="failed";recommendation.failure_information=str(error)[:2000]
        await db.commit()
@celery_app.task(bind=True,name="wardrobe.recommend",max_retries=3)
def recommend(self,job_id:str)->None:
    try:asyncio.run(_run_recommendation(UUID(job_id)))
    except Exception as exc:
        if self.request.retries>=self.max_retries:
            asyncio.run(_mark_final_failure(UUID(job_id),exc));raise
        raise self.retry(exc=exc,countdown=min(60,2 ** (self.request.retries+1)))
