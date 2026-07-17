from uuid import UUID
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from .models import ClothingItem
class ClothingRepository:
    def __init__(self,db:AsyncSession):self.db=db
    async def list_for_user(self,user_id:UUID)->list[ClothingItem]:return list((await self.db.scalars(select(ClothingItem).where(ClothingItem.user_id==user_id,ClothingItem.is_archived.is_(False)).order_by(ClothingItem.created_at.desc()))).all())
    async def get_for_user(self,item_id:UUID,user_id:UUID)->ClothingItem|None:return await self.db.scalar(select(ClothingItem).where(ClothingItem.id==item_id,ClothingItem.user_id==user_id,ClothingItem.is_archived.is_(False)))
    async def add(self,item:ClothingItem)->ClothingItem:self.db.add(item);await self.db.commit();await self.db.refresh(item);return item
    async def save(self,item:ClothingItem)->ClothingItem:await self.db.commit();await self.db.refresh(item);return item
