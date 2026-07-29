from fastapi import FastAPI,Depends,HTTPException
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import get_settings
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.deps import get_db
from app.auth.router import router as auth_router
from app.wardrobe.router import router as wardrobe_router
from app.media.router import router as media_router
from app.wear_tracking.router import router as wear_router
from app.insights.router import router as insights_router
from app.recommendations.router import router as recommendation_router
from app.recommendations.preferences import router as preference_router
from app.recommendations.jobs import router as jobs_router
from app.recommendations.remodel import router as remodel_router
app=FastAPI(title="Flagship Wardrobe API",version="0.1.0")
settings=get_settings()
app.add_middleware(CORSMiddleware,allow_origins=settings.cors_origins,allow_credentials=True,allow_methods=["GET","POST","PATCH","PUT","DELETE","OPTIONS"],allow_headers=["Authorization","Content-Type","Idempotency-Key","X-Dev-User","X-Request-ID"])
app.include_router(auth_router,prefix="/api")
app.include_router(wardrobe_router,prefix="/api")
app.include_router(media_router,prefix="/api")
app.include_router(wear_router,prefix="/api")
app.include_router(insights_router,prefix="/api")
app.include_router(recommendation_router,prefix="/api")
app.include_router(preference_router,prefix="/api")
app.include_router(jobs_router,prefix="/api")
app.include_router(remodel_router,prefix="/api")
@app.get("/health",tags=["system"])
async def health()->dict[str,str]:return {"status":"ok"}
@app.get("/ready",tags=["system"])
async def ready(db:AsyncSession=Depends(get_db))->dict[str,str]:
    try:await db.execute(text("select 1"))
    except Exception as exc:raise HTTPException(status_code=503,detail="database unavailable") from exc
    return {"status":"ready"}
