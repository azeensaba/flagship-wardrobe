from datetime import datetime
from uuid import UUID
from fastapi import APIRouter,Depends,Header
from pydantic import BaseModel,ConfigDict
from sqlalchemy.ext.asyncio import AsyncSession
from app.auth.deps import CurrentUser
from app.core.deps import get_db
from app.wardrobe.repository import ClothingRepository
from .repository import WearRepository
from .service import WearService
class WearOut(BaseModel):model_config=ConfigDict(from_attributes=True);id:UUID;item_id:UUID;worn_at:datetime
router=APIRouter(prefix="/wear-events",tags=["wear tracking"])
@router.post("/items/{item_id}",response_model=WearOut,status_code=201)
async def wore_today(item_id:UUID,user:CurrentUser,idempotency_key:str=Header(alias="Idempotency-Key"),db:AsyncSession=Depends(get_db)):return await WearService(ClothingRepository(db),WearRepository(db)).wear_today(user,item_id,idempotency_key)
