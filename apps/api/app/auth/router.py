from fastapi import APIRouter
from .deps import CurrentUser
router=APIRouter(prefix="/auth",tags=["auth"])
@router.get("/me")
async def me(user:CurrentUser)->dict[str,str|None]:return {"id":str(user.id),"email":user.email}
