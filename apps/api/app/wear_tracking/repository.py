from datetime import datetime
from uuid import UUID
from sqlalchemy import func,select
from sqlalchemy.ext.asyncio import AsyncSession
from .models import WearEvent
class WearRepository:
 def __init__(self,db:AsyncSession):self.db=db
 async def add(self,event:WearEvent)->WearEvent:self.db.add(event);await self.db.commit();await self.db.refresh(event);return event
 async def find_by_key(self,user_id:UUID,key:str)->WearEvent|None:return await self.db.scalar(select(WearEvent).where(WearEvent.user_id==user_id,WearEvent.idempotency_key==key))
 async def latest(self,user_id:UUID,item_id:UUID)->WearEvent|None:return await self.db.scalar(select(WearEvent).where(WearEvent.user_id==user_id,WearEvent.item_id==item_id).order_by(WearEvent.worn_at.desc()).limit(1))
 async def history(self,user_id:UUID,item_id:UUID)->list[WearEvent]:return list((await self.db.scalars(select(WearEvent).where(WearEvent.user_id==user_id,WearEvent.item_id==item_id).order_by(WearEvent.worn_at.desc()))).all())
