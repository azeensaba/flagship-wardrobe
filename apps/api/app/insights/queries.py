from datetime import UTC,datetime,timedelta
from uuid import UUID
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
class InsightsQueries:
 def __init__(self,db:AsyncSession):self.db=db
 async def summary(self,user_id:UUID,days:int)->dict[str,object]:
  since=datetime.now(UTC)-timedelta(days=days);row=(await self.db.execute(text("""WITH active AS (SELECT id FROM clothing_items WHERE user_id=:uid AND is_archived=false), worn AS (SELECT DISTINCT item_id FROM wear_events WHERE user_id=:uid AND worn_at>=:since) SELECT (SELECT count(*) FROM active) AS total_items,(SELECT count(*) FROM worn) AS worn_items,(SELECT count(*) FROM wear_events WHERE user_id=:uid AND worn_at>=:since) AS wears"""),{"uid":user_id,"since":since})).mappings().one();total=int(row["total_items"] or 0);worn=int(row["worn_items"] or 0);return {"period_days":days,"total_items":total,"worn_items":worn,"wears":int(row["wears"] or 0),"utilization":round(worn/total*100,1) if total else 0.0}
 async def wear_rankings(self,user_id:UUID,days:int)->list[dict[str,object]]:
  since=datetime.now(UTC)-timedelta(days=days);rows=(await self.db.execute(text("""SELECT c.id,c.name,c.category,count(w.id) AS wear_count,max(w.worn_at) AS last_worn_at FROM clothing_items c LEFT JOIN wear_events w ON w.item_id=c.id AND w.worn_at>=:since WHERE c.user_id=:uid AND c.is_archived=false GROUP BY c.id ORDER BY wear_count DESC,c.name"""),{"uid":user_id,"since":since})).mappings().all();return [dict(r) for r in rows]

async def dormant(self,user_id:UUID,days:int=90)->list[dict[str,object]]:
 since=datetime.now(UTC)-timedelta(days=days);rows=(await self.db.execute(text("""SELECT c.id,c.name,c.category,max(w.worn_at) AS last_worn_at FROM clothing_items c LEFT JOIN wear_events w ON w.item_id=c.id WHERE c.user_id=:uid AND c.is_archived=false GROUP BY c.id HAVING max(w.worn_at) IS NULL OR max(w.worn_at)<:since ORDER BY max(w.worn_at) NULLS FIRST"""),{"uid":user_id,"since":since})).mappings().all();return [dict(r) for r in rows]

async def categories(self,user_id:UUID,days:int)->list[dict[str,object]]:
 since=datetime.now(UTC)-timedelta(days=days);rows=(await self.db.execute(text("""SELECT c.category,count(DISTINCT c.id) AS items,count(w.id) AS wears,count(DISTINCT CASE WHEN w.worn_at>=:since THEN c.id END) AS used_items FROM clothing_items c LEFT JOIN wear_events w ON w.item_id=c.id AND w.worn_at>=:since WHERE c.user_id=:uid AND c.is_archived=false GROUP BY c.category ORDER BY c.category"""),{"uid":user_id,"since":since})).mappings().all();return [{**dict(r),"utilization":round(int(r["used_items"])/int(r["items"])*100,1) if r["items"] else 0} for r in rows]

async def average_interval_days(self,user_id:UUID)->float|None:
 value=await self.db.scalar(text("""WITH ordered AS (SELECT worn_at,lag(worn_at) OVER (PARTITION BY item_id ORDER BY worn_at) prev FROM wear_events WHERE user_id=:uid), diffs AS (SELECT extract(epoch FROM (worn_at-prev))/86400.0 days FROM ordered WHERE prev IS NOT NULL) SELECT avg(days) FROM diffs"""),{"uid":user_id});return round(float(value),1) if value is not None else None

async def cost_per_wear(self,user_id:UUID)->list[dict[str,object]]:
 rows=(await self.db.execute(text("""SELECT c.id,c.name,c.purchase_price,count(w.id) AS wear_count,CASE WHEN count(w.id)>0 AND c.purchase_price IS NOT NULL THEN round(c.purchase_price/count(w.id),2) END AS cost_per_wear FROM clothing_items c LEFT JOIN wear_events w ON w.item_id=c.id WHERE c.user_id=:uid AND c.is_archived=false GROUP BY c.id HAVING c.purchase_price IS NOT NULL ORDER BY cost_per_wear DESC NULLS FIRST"""),{"uid":user_id})).mappings().all();return [dict(r) for r in rows]

async def remodel_outcomes(self,user_id:UUID,window_days:int=90)->list[dict[str,object]]:
 rows=(await self.db.execute(text("""SELECT r.item_id,c.name,r.remodeled_at,LEAST(:days,GREATEST(0,EXTRACT(day FROM (now()-r.remodeled_at))))::int AS observed_after_days,(SELECT count(*) FROM wear_events w WHERE w.item_id=r.item_id AND w.user_id=:uid AND w.worn_at>=r.remodeled_at-(:days||' days')::interval AND w.worn_at<r.remodeled_at) AS before_wears,(SELECT count(*) FROM wear_events w WHERE w.item_id=r.item_id AND w.user_id=:uid AND w.worn_at>=r.remodeled_at AND w.worn_at<LEAST(now(),r.remodeled_at+(:days||' days')::interval)) AS after_wears FROM remodel_events r JOIN clothing_items c ON c.id=r.item_id WHERE r.user_id=:uid ORDER BY r.remodeled_at DESC"""),{"uid":user_id,"days":window_days})).mappings().all();return [{**dict(r),"improvement":int(r["after_wears"])-int(r["before_wears"])} for r in rows]

async def recommendation_success_rate(self,user_id:UUID)->dict[str,object]:
 rows=await self.remodel_outcomes(user_id,90);eligible=[r for r in rows if int(r["observed_after_days"])>=90 and (int(r["before_wears"])>0 or int(r["after_wears"])>0)];successful=[r for r in eligible if int(r["after_wears"])>int(r["before_wears"])];return {"evaluated":len(eligible),"successful":len(successful),"rate":round(len(successful)/len(eligible)*100,1) if eligible else None}
