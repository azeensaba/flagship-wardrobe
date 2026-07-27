from datetime import datetime
from uuid import UUID
from fastapi import APIRouter,Depends
from pydantic import BaseModel
from sqlalchemy import func,select
from sqlalchemy.ext.asyncio import AsyncSession
from app.auth.deps import CurrentUser
from app.core.deps import get_db
from app.wardrobe.models import ClothingItem
from app.wear_tracking.models import WearEvent
from .models import ItemPreference
from .rules import evaluate_underuse
class RuleRecommendation(BaseModel):item_id:UUID;name:str;decision:str;reason:str;days_since_worn:int|None;excluded:bool
router=APIRouter(prefix="/recommendations",tags=["recommendations"])
@router.get("",response_model=list[RuleRecommendation])
async def recommendations(user:CurrentUser,db:AsyncSession=Depends(get_db)):
    items=list((await db.scalars(select(ClothingItem).where(ClothingItem.user_id==user.id,ClothingItem.is_archived.is_(False)))).all());out=[]
    for item in items:
        last=await db.scalar(select(func.max(WearEvent.worn_at)).where(WearEvent.user_id==user.id,WearEvent.item_id==item.id));pref=await db.scalar(select(ItemPreference).where(ItemPreference.user_id==user.id,ItemPreference.item_id==item.id));result=evaluate_underuse(last,item.created_at,pref.sentimental if pref else False,pref.seasonal_exempt if pref else False);out.append(RuleRecommendation(item_id=item.id,name=item.name,decision=result.decision,reason=result.reason,days_since_worn=result.days_since_worn,excluded=result.excluded))
    return sorted(out,key=lambda r:(r.excluded,-(r.days_since_worn or -1)))
