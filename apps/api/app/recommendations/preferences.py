from uuid import UUID
from fastapi import APIRouter,Depends,HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.auth.deps import CurrentUser
from app.core.deps import get_db
from app.wardrobe.repository import ClothingRepository
from .models import ItemPreference
class PreferenceIn(BaseModel):sentimental:bool=False;seasonal_exempt:bool=False;notes:str|None=None
class PreferenceOut(PreferenceIn):item_id:UUID
router=APIRouter(prefix="/items",tags=["preferences"])
@router.put("/{item_id}/preferences",response_model=PreferenceOut)
async def set_preferences(item_id:UUID,data:PreferenceIn,user:CurrentUser,db:AsyncSession=Depends(get_db)):
    if not await ClothingRepository(db).get_for_user(item_id,user.id):raise HTTPException(404,"clothing item not found")
    pref=await db.scalar(select(ItemPreference).where(ItemPreference.user_id==user.id,ItemPreference.item_id==item_id))
    if not pref:pref=ItemPreference(user_id=user.id,item_id=item_id);db.add(pref)
    pref.sentimental=data.sentimental;pref.seasonal_exempt=data.seasonal_exempt;pref.notes=data.notes;await db.commit();return PreferenceOut(item_id=item_id,**data.model_dump())
