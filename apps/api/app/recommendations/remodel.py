from datetime import UTC,datetime
from uuid import UUID
from fastapi import APIRouter,Depends,HTTPException
from pydantic import BaseModel,Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.auth.deps import CurrentUser
from app.core.deps import get_db
from app.wardrobe.models import ClothingItem
from .models import Recommendation,RemodelEvent
class RemodelIn(BaseModel):recommendation_id:UUID|None=None;notes:str|None=Field(default=None,max_length=1000)
class RemodelOut(BaseModel):id:UUID;item_id:UUID;remodeled_at:datetime
router=APIRouter(prefix="/items",tags=["remodeling"])
@router.post("/{item_id}/remodel",response_model=RemodelOut,status_code=201)
async def mark_remodeled(item_id:UUID,data:RemodelIn,user:CurrentUser,db:AsyncSession=Depends(get_db)):
    item=await db.scalar(select(ClothingItem).where(ClothingItem.id==item_id,ClothingItem.user_id==user.id,ClothingItem.is_archived.is_(False)))
    if not item:raise HTTPException(404,"clothing item not found")
    if data.recommendation_id:
        rec=await db.scalar(select(Recommendation).where(Recommendation.id==data.recommendation_id,Recommendation.user_id==user.id,Recommendation.item_id==item_id))
        if not rec:raise HTTPException(404,"recommendation not found")
        rec.user_outcome="remodeled"
    event=RemodelEvent(user_id=user.id,item_id=item_id,recommendation_id=data.recommendation_id,remodeled_at=datetime.now(UTC),notes=data.notes);db.add(event);await db.commit();await db.refresh(event);return RemodelOut(id=event.id,item_id=item_id,remodeled_at=event.remodeled_at)
