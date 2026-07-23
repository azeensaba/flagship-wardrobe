from decimal import Decimal
from uuid import UUID
from fastapi import APIRouter,Depends,Response,status
from sqlalchemy import func,select
from sqlalchemy.ext.asyncio import AsyncSession
from app.auth.deps import CurrentUser
from app.core.deps import get_db
from app.media.models import MediaAsset
from app.media.storage import storage
from app.wear_tracking.models import WearEvent
from .repository import ClothingRepository
from .schemas import ItemCreate,ItemOut,ItemUpdate,ItemView
from .service import ClothingService
router=APIRouter(prefix="/items",tags=["wardrobe"])
def service(db:AsyncSession=Depends(get_db))->ClothingService:return ClothingService(ClothingRepository(db))
async def view(item,user,db):
 media=await db.scalar(select(MediaAsset).where(MediaAsset.item_id==item.id,MediaAsset.user_id==user.id,MediaAsset.status=="uploaded").order_by(MediaAsset.created_at).limit(1));count,last=(await db.execute(select(func.count(WearEvent.id),func.max(WearEvent.worn_at)).where(WearEvent.item_id==item.id,WearEvent.user_id==user.id))).one();cpw=(item.purchase_price/Decimal(count)).quantize(Decimal("0.01")) if item.purchase_price is not None and count else None;return ItemView.model_validate(item).model_copy(update={"image_url":storage().presign_get(media.thumbnail_key or media.object_key) if media else None,"wear_count":count,"last_worn_at":last,"cost_per_wear":cpw})
@router.post("",response_model=ItemOut,status_code=201)
async def create_item(data:ItemCreate,user:CurrentUser,svc:ClothingService=Depends(service)):return await svc.create(user,data)
@router.get("",response_model=list[ItemView])
async def list_items(user:CurrentUser,db:AsyncSession=Depends(get_db)):
 items=await ClothingRepository(db).list_for_user(user.id);return [await view(i,user,db) for i in items]
@router.get("/{item_id}",response_model=ItemView)
async def get_item(item_id:UUID,user:CurrentUser,db:AsyncSession=Depends(get_db),svc:ClothingService=Depends(service)):return await view(await svc.get(user,item_id),user,db)
@router.patch("/{item_id}",response_model=ItemOut)
async def update_item(item_id:UUID,data:ItemUpdate,user:CurrentUser,svc:ClothingService=Depends(service)):return await svc.update(user,item_id,data)
@router.delete("/{item_id}",status_code=status.HTTP_204_NO_CONTENT)
async def delete_item(item_id:UUID,user:CurrentUser,svc:ClothingService=Depends(service))->Response:await svc.archive(user,item_id);return Response(status_code=204)
