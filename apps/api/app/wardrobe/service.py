from uuid import UUID
from fastapi import HTTPException
from app.users.models import User
from .models import ClothingItem
from .repository import ClothingRepository
from .schemas import ItemCreate,ItemUpdate
class ClothingService:
    def __init__(self,repo:ClothingRepository):self.repo=repo
    async def create(self,user:User,data:ItemCreate)->ClothingItem:return await self.repo.add(ClothingItem(user_id=user.id,**data.model_dump()))
    async def get(self,user:User,item_id:UUID)->ClothingItem:
        item=await self.repo.get_for_user(item_id,user.id)
        if not item:raise HTTPException(404,"clothing item not found")
        return item
    async def update(self,user:User,item_id:UUID,data:ItemUpdate)->ClothingItem:
        item=await self.get(user,item_id)
        for k,v in data.model_dump(exclude_unset=True).items():setattr(item,k,v)
        return await self.repo.save(item)
    async def archive(self,user:User,item_id:UUID)->None:item=await self.get(user,item_id);item.is_archived=True;await self.repo.save(item)
