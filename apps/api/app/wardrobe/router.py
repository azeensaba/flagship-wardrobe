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
@router.get("",response_model=list[ItemOut])
async def list_items(user:CurrentUser,db:AsyncSession=Depends(get_db)):return await ClothingRepository(db).list_for_user(user.id)
@router.get("/{item_id}",response_model=ItemOut)
async def get_item(item_id:UUID,user:CurrentUser,svc:ClothingService=Depends(service)):return await svc.get(user,item_id)
@router.patch("/{item_id}",response_model=ItemOut)
async def update_item(item_id:UUID,data:ItemUpdate,user:CurrentUser,svc:ClothingService=Depends(service)):return await svc.update(user,item_id,data)
@router.delete("/{item_id}",status_code=status.HTTP_204_NO_CONTENT)
async def delete_item(item_id:UUID,user:CurrentUser,svc:ClothingService=Depends(service))->Response:await svc.archive(user,item_id);return Response(status_code=204)
