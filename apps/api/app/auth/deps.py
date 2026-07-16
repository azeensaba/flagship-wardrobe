from typing import Annotated
from fastapi import Depends,Header,HTTPException
from fastapi.security import HTTPAuthorizationCredentials,HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import get_settings
from app.core.deps import get_db
from app.users.models import User
from .tokens import decode_access_token
bearer=HTTPBearer(auto_error=False);settings=get_settings()
async def current_user(credentials:Annotated[HTTPAuthorizationCredentials|None,Depends(bearer)],db:Annotated[AsyncSession,Depends(get_db)],x_dev_user:Annotated[str|None,Header()]=None)->User:
    if settings.auth_mode=="development":
        if settings.environment=="production": raise RuntimeError("development auth is disabled in production")
        subject=x_dev_user or "local-user"; claims={"sub":subject,"email":f"{subject}@local.invalid"}
    else:
        if not credentials: raise HTTPException(401,"authentication required")
        claims=decode_access_token(credentials.credentials)
    subject=str(claims["sub"])
    user=await db.scalar(select(User).where(User.oidc_subject==subject))
    if user:return user
    user=User(oidc_subject=subject,email=str(claims.get("email")) if claims.get("email") else None);db.add(user);await db.commit();await db.refresh(user);return user
CurrentUser=Annotated[User,Depends(current_user)]
