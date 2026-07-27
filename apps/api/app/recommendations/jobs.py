from uuid import UUID
from fastapi import APIRouter,Depends,HTTPException
from pydantic import BaseModel,ConfigDict
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.auth.deps import CurrentUser
from app.core.deps import get_db
from .models import BackgroundJob
class JobOut(BaseModel):
    model_config=ConfigDict(from_attributes=True);id:UUID;kind:str;status:str;result:dict[str,object]|None;attempts:int;error:str|None
router=APIRouter(prefix="/jobs",tags=["jobs"])
@router.get("/{job_id}",response_model=JobOut)
async def get_job(job_id:UUID,user:CurrentUser,db:AsyncSession=Depends(get_db)):
    job=await db.scalar(select(BackgroundJob).where(BackgroundJob.id==job_id,BackgroundJob.user_id==user.id))
    if not job:raise HTTPException(404,"job not found")
    return job
