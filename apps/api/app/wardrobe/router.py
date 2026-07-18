from uuid import UUID
from fastapi import APIRouter,Depends,Response,status
from sqlalchemy.ext.asyncio import AsyncSession
from app.auth.deps import CurrentUser
from app.core.deps import get_db
from .repository import ClothingRepository
from .schemas import ItemCreate,ItemOut,ItemUpdate
from .service import ClothingService
router=APIRouter(prefix="/items",tags=["wardrobe"])
def service(db:AsyncSession=Depends(get_db))->ClothingService:return ClothingService(ClothingRepository(db))
@router.post("",response_model=ItemOut,status_code=201)
async def create_item(data:ItemCreate,user:CurrentUser,svc:ClothingService=Depends(service)):return await svc.create(user,data)
