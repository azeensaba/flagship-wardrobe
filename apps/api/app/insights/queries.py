from datetime import UTC,datetime,timedelta
from uuid import UUID
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
class InsightsQueries:
 def __init__(self,db:AsyncSession):self.db=db
 async def summary(self,user_id:UUID,days:int)->dict[str,object]:
  since=datetime.now(UTC)-timedelta(days=days)
  row=(await self.db.execute(text("""WITH active AS (SELECT id FROM clothing_items WHERE user_id=:uid AND is_archived=false), worn AS (SELECT DISTINCT item_id FROM wear_events WHERE user_id=:uid AND worn_at>=:since) SELECT (SELECT count(*) FROM active) AS total_items,(SELECT count(*) FROM worn) AS worn_items,(SELECT count(*) FROM wear_events WHERE user_id=:uid AND worn_at>=:since) AS wears"""),{"uid":user_id,"since":since})).mappings().one();total=int(row["total_items"] or 0);worn=int(row["worn_items"] or 0);return {"period_days":days,"total_items":total,"worn_items":worn,"wears":int(row["wears"] or 0),"utilization":round(worn/total*100,1) if total else 0.0}
