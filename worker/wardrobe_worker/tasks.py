import asyncio
from datetime import UTC,datetime
from io import BytesIO
from uuid import UUID
from PIL import Image
from opentelemetry import metrics
from app.core.db import SessionLocal
from app.media.models import MediaAsset
from app.media.storage import storage
from app.recommendations.ai import PROMPT_VERSION,VisionClient
from app.recommendations.models import BackgroundJob,Recommendation
from .celery_app import celery_app
meter=metrics.get_meter("wardrobe.jobs");ai_latency=meter.create_histogram("ai.request.duration",unit="ms");ai_failures=meter.create_counter("ai.request.failures");job_duration=meter.create_histogram("background_job.duration",unit="ms")
async def _run_recommendation(job_id:UUID)->None:
    async with SessionLocal() as db:
        job=await db.get(BackgroundJob,job_id)
        if not job or job.status=="completed":return
        job.status="processing";job.started_at=job.started_at or datetime.now(UTC);job.attempts+=1;job.error=None;await db.commit();recommendation=await db.get(Recommendation,UUID(str(job.payload["recommendation_id"])))
        try:
            image=storage().download(str(job.payload["object_key"]));result,latency=VisionClient().reinvent(image,str(job.payload["content_type"]),str(job.payload["target_style"]));data=result.model_dump(mode="json");job.status="completed";job.result=data;job.finished_at=datetime.now(UTC);recommendation.status="completed";recommendation.structured_response=data;recommendation.latency_ms=latency;recommendation.prompt_version=PROMPT_VERSION;recommendation.completed_at=datetime.now(UTC);ai_latency.record(latency,{"model":str(recommendation.model_id)});job_duration.record((job.finished_at-job.started_at).total_seconds()*1000,{"kind":job.kind,"status":"completed"});await db.commit()
        except Exception as exc:
            job.status="retrying";job.error=str(exc)[:2000];recommendation.status="processing";recommendation.failure_information=str(exc)[:2000];await db.commit();raise
async def _mark_final_failure(job_id:UUID,error:Exception)->None:
    async with SessionLocal() as db:
        job=await db.get(BackgroundJob,job_id)
        if not job:return
        job.status="failed";job.error=str(error)[:2000];job.finished_at=datetime.now(UTC)
        recommendation=await db.get(Recommendation,UUID(str(job.payload["recommendation_id"])))
        if recommendation:
            recommendation.status="failed";recommendation.failure_information=str(error)[:2000];ai_failures.add(1,{"model":str(recommendation.model_id)})
        if job.started_at:job_duration.record((job.finished_at-job.started_at).total_seconds()*1000,{"kind":job.kind,"status":"failed"})
        await db.commit()
@celery_app.task(bind=True,name="wardrobe.recommend",max_retries=3)
def recommend(self,job_id:str)->None:
    try:asyncio.run(_run_recommendation(UUID(job_id)))
    except Exception as exc:
        if self.request.retries>=self.max_retries:
            asyncio.run(_mark_final_failure(UUID(job_id),exc));raise
        raise self.retry(exc=exc,countdown=min(60,2 ** (self.request.retries+1)))
@celery_app.task(bind=True,name="wardrobe.thumbnail",autoretry_for=(Exception,),retry_backoff=True,retry_kwargs={"max_retries":3})
def thumbnail(self,media_id:str)->None:asyncio.run(_thumbnail(UUID(media_id)))
async def _thumbnail(media_id:UUID)->None:
    async with SessionLocal() as db:
        asset=await db.get(MediaAsset,media_id)
        if not asset or asset.thumbnail_key:return
        original=storage().download(asset.object_key)
        with Image.open(BytesIO(original)) as image:
            image.verify()
        with Image.open(BytesIO(original)) as image:
            image.thumbnail((640,800));out=BytesIO();fmt="WEBP";image.convert("RGB").save(out,format=fmt,quality=82)
        key=asset.object_key.rsplit(".",1)[0]+".thumb.webp";storage().upload(key,out.getvalue(),"image/webp");asset.thumbnail_key=key;asset.status="ready";await db.commit()
