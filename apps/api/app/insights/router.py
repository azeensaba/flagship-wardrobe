from fastapi import APIRouter,Depends,Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.auth.deps import CurrentUser
from app.core.deps import get_db
from .queries import InsightsQueries
router=APIRouter(prefix="/insights",tags=["insights"])
@router.get("")
async def insights(user:CurrentUser,days:int=Query(90,ge=30,le=365),db:AsyncSession=Depends(get_db))->dict[str,object]:
 q=InsightsQueries(db);rank=await q.wear_rankings(user.id,days);return {"summary":await q.summary(user.id,days),"most_worn":rank[:5],"least_worn":list(reversed(rank[-5:])),"dormant":await q.dormant(user.id,90),"categories":await q.categories(user.id,days),"average_interval_days":await q.average_interval_days(user.id),"cost_per_wear":await q.cost_per_wear(user.id),"remodel_outcomes":await q.remodel_outcomes(user.id,90),"recommendation_success":await q.recommendation_success_rate(user.id)}
