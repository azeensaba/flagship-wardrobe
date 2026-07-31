from decimal import Decimal
from uuid import UUID
from fastapi import APIRouter,Depends,Response,status
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from app.auth.deps import CurrentUser
from app.core.deps import get_db
from app.media.storage import storage
from .repository import ClothingRepository
from .schemas import ItemCreate,ItemOut,ItemUpdate,ItemView
from .service import ClothingService
router=APIRouter(prefix="/items",tags=["wardrobe"])
def service(db:AsyncSession=Depends(get_db))->ClothingService:return ClothingService(ClothingRepository(db))
VIEW_SQL="""WITH wear AS (SELECT item_id,count(*) AS wear_count,max(worn_at) AS last_worn_at FROM wear_events WHERE user_id=:uid GROUP BY item_id), media_ranked AS (SELECT item_id,coalesce(thumbnail_key,object_key) AS image_key,row_number() OVER (PARTITION BY item_id ORDER BY created_at) AS rn FROM media_assets WHERE user_id=:uid AND status IN ('uploaded','ready')) SELECT c.id,c.name,c.category,c.color,c.purchase_price,c.purchase_date,c.seasonality,c.notes,c.created_at,coalesce(w.wear_count,0) AS wear_count,w.last_worn_at,m.image_key FROM clothing_items c LEFT JOIN wear w ON w.item_id=c.id LEFT JOIN media_ranked m ON m.item_id=c.id AND m.rn=1 WHERE c.user_id=:uid AND c.is_archived=false {item_filter} ORDER BY c.created_at DESC"""
def _view_from_row(row)->ItemView:
    count=int(row["wear_count"] or 0);price=row["purchase_price"];cpw=(price/Decimal(count)).quantize(Decimal("0.01")) if price is not None and count else None
    return ItemView(id=row["id"],name=row["name"],category=row["category"],color=row["color"],purchase_price=price,purchase_date=row["purchase_date"],seasonality=row["seasonality"],notes=row["notes"],created_at=row["created_at"],image_url=storage().presign_get(row["image_key"]) if row["image_key"] else None,wear_count=count,last_worn_at=row["last_worn_at"],cost_per_wear=cpw)
@router.post("",response_model=ItemOut,status_code=201)
async def create_item(data:ItemCreate,user:CurrentUser,svc:ClothingService=Depends(service)):return await svc.create(user,data)
@router.get("",response_model=list[ItemView])
async def list_items(user:CurrentUser,db:AsyncSession=Depends(get_db)):
    rows=(await db.execute(text(VIEW_SQL.format(item_filter="")),{"uid":user.id})).mappings().all();return [_view_from_row(row) for row in rows]
@router.get("/{item_id}",response_model=ItemView)
async def get_item(item_id:UUID,user:CurrentUser,db:AsyncSession=Depends(get_db),svc:ClothingService=Depends(service)):
    await svc.get(user,item_id);row=(await db.execute(text(VIEW_SQL.format(item_filter="AND c.id=:item_id")),{"uid":user.id,"item_id":item_id})).mappings().one();return _view_from_row(row)
@router.patch("/{item_id}",response_model=ItemOut)
async def update_item(item_id:UUID,data:ItemUpdate,user:CurrentUser,svc:ClothingService=Depends(service)):return await svc.update(user,item_id,data)
@router.delete("/{item_id}",status_code=status.HTTP_204_NO_CONTENT)
async def delete_item(item_id:UUID,user:CurrentUser,svc:ClothingService=Depends(service))->Response:await svc.archive(user,item_id);return Response(status_code=204)
