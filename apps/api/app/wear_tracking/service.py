from datetime import UTC,datetime,timedelta
from fastapi import HTTPException
from app.users.models import User
from app.wardrobe.repository import ClothingRepository
from .models import WearEvent
from .repository import WearRepository
class WearService:
 def __init__(self,items:ClothingRepository,wears:WearRepository):self.items=items;self.wears=wears
 async def wear_today(self,user:User,item_id,idempotency_key:str)->WearEvent:
  item=await self.items.get_for_user(item_id,user.id)
  if not item:raise HTTPException(404,"clothing item not found")
  existing=await self.wears.find_by_key(user.id,idempotency_key)
  if existing:return existing
  now=datetime.now(UTC);latest=await self.wears.latest(user.id,item.id)
  if latest and now-latest.worn_at<timedelta(minutes=2):raise HTTPException(409,"recent wear already recorded")
  return await self.wears.add(WearEvent(user_id=user.id,item_id=item.id,worn_at=now,idempotency_key=idempotency_key))
