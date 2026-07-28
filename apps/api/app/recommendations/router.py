from uuid import UUID
from fastapi import APIRouter,Depends,Header,HTTPException
from pydantic import BaseModel,Field
from sqlalchemy import func,select
from sqlalchemy.ext.asyncio import AsyncSession
from app.auth.deps import CurrentUser
from app.core.config import get_settings
from app.core.deps import get_db
from app.core.queue import queue
from app.media.models import MediaAsset
from app.wardrobe.models import ClothingItem
from app.wear_tracking.models import WearEvent
from .models import BackgroundJob,ItemPreference,Recommendation
from .rate_limit import enforce_ai_rate_limit
from .rules import evaluate_underuse
class RuleRecommendation(BaseModel):item_id:UUID;name:str;decision:str;reason:str;days_since_worn:int|None;excluded:bool
class ReinventRequest(BaseModel):target_style:str=Field(pattern="^(minimalist|streetwear|feminine|modest|y2k)$")
class ReinventQueued(BaseModel):job_id:UUID;recommendation_id:UUID;status:str="queued"
router=APIRouter(prefix="/recommendations",tags=["recommendations"])
@router.get("",response_model=list[RuleRecommendation])
async def recommendations(user:CurrentUser,db:AsyncSession=Depends(get_db)):
    items=list((await db.scalars(select(ClothingItem).where(ClothingItem.user_id==user.id,ClothingItem.is_archived.is_(False)))).all());out=[]
    for item in items:
        last=await db.scalar(select(func.max(WearEvent.worn_at)).where(WearEvent.user_id==user.id,WearEvent.item_id==item.id));pref=await db.scalar(select(ItemPreference).where(ItemPreference.user_id==user.id,ItemPreference.item_id==item.id));result=evaluate_underuse(last,item.created_at,pref.sentimental if pref else False,pref.seasonal_exempt if pref else False);out.append(RuleRecommendation(item_id=item.id,name=item.name,decision=result.decision,reason=result.reason,days_since_worn=result.days_since_worn,excluded=result.excluded))
    return sorted(out,key=lambda r:(r.excluded,-(r.days_since_worn or -1)))
@router.post("/{item_id}/reinvent",response_model=ReinventQueued,status_code=202)
async def reinvent(item_id:UUID,data:ReinventRequest,user:CurrentUser,idempotency_key:str=Header(alias="Idempotency-Key"),db:AsyncSession=Depends(get_db)):
    await enforce_ai_rate_limit(str(user.id));item=await db.scalar(select(ClothingItem).where(ClothingItem.id==item_id,ClothingItem.user_id==user.id,ClothingItem.is_archived.is_(False)))
    if not item:raise HTTPException(404,"clothing item not found")
    existing=await db.scalar(select(BackgroundJob).where(BackgroundJob.user_id==user.id,BackgroundJob.idempotency_key==idempotency_key))
    if existing:return ReinventQueued(job_id=existing.id,recommendation_id=UUID(str(existing.payload["recommendation_id"])),status=existing.status)
    media=await db.scalar(select(MediaAsset).where(MediaAsset.item_id==item.id,MediaAsset.user_id==user.id,MediaAsset.status.in_(["uploaded","ready"])).order_by(MediaAsset.created_at).limit(1))
    if not media:raise HTTPException(409,"upload a garment image before requesting reinvention")
    settings=get_settings();rec=Recommendation(user_id=user.id,item_id=item.id,decision="reinvent",reason="User requested AI-assisted reinvention.",target_style=data.target_style,provider="openai-compatible",model_id=settings.ai_model,prompt_version="reinvent-v1",status="queued");db.add(rec);await db.flush();job=BackgroundJob(user_id=user.id,item_id=item.id,kind="ai_reinvention",status="queued",idempotency_key=idempotency_key,payload={"recommendation_id":str(rec.id),"object_key":media.object_key,"content_type":media.content_type,"target_style":data.target_style});db.add(job);await db.commit();queue.send_task("wardrobe.recommend",args=[str(job.id)],task_id=str(job.id));return ReinventQueued(job_id=job.id,recommendation_id=rec.id)
