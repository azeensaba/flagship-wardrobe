from pathlib import PurePosixPath
from uuid import UUID,uuid4
from fastapi import APIRouter,Depends,HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.auth.deps import CurrentUser
from app.core.config import get_settings
from app.core.deps import get_db
from app.core.queue import queue
from app.wardrobe.repository import ClothingRepository
from .models import MediaAsset
from .schemas import UploadRequest,UploadTicket
from .storage import storage
router=APIRouter(prefix="/media",tags=["media"]);ALLOWED={"image/jpeg":"jpg","image/png":"png","image/webp":"webp"}
@router.post("/uploads",response_model=UploadTicket,status_code=201)
async def create_upload(data:UploadRequest,user:CurrentUser,db:AsyncSession=Depends(get_db))->UploadTicket:
    settings=get_settings()
    if data.content_type not in ALLOWED:raise HTTPException(415,"unsupported image type")
    if data.size_bytes>settings.max_upload_bytes:raise HTTPException(413,"image exceeds upload limit")
    item=await ClothingRepository(db).get_for_user(data.item_id,user.id)
    if not item:raise HTTPException(404,"clothing item not found")
    key=str(PurePosixPath("users")/str(user.id)/"items"/str(item.id)/f"{uuid4()}.{ALLOWED[data.content_type]}")
    asset=MediaAsset(user_id=user.id,item_id=item.id,object_key=key,content_type=data.content_type,size_bytes=data.size_bytes);db.add(asset);await db.commit();await db.refresh(asset)
    signed=storage().presign_post(key,data.content_type,settings.max_upload_bytes)
    return UploadTicket(media_id=asset.id,url=str(signed["url"]),fields={str(k):str(v) for k,v in dict(signed["fields"]).items()})
@router.post("/{media_id}/complete",status_code=204)
async def complete_upload(media_id:UUID,user:CurrentUser,db:AsyncSession=Depends(get_db))->None:
    asset=await db.scalar(select(MediaAsset).where(MediaAsset.id==media_id,MediaAsset.user_id==user.id))
    if not asset:raise HTTPException(404,"media not found")
    asset.status="uploaded";await db.commit();queue.send_task("wardrobe.thumbnail",args=[str(asset.id)],task_id=f"thumbnail-{asset.id}")
