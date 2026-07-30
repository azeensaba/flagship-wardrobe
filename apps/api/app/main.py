from fastapi import FastAPI,Depends,HTTPException,Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.middleware.trustedhost import TrustedHostMiddleware
import sentry_sdk
from app.core.config import get_settings
from app.core.deps import get_db
from app.core.logging import configure_logging
from app.core.middleware import RequestContextMiddleware
from app.core.telemetry import configure_telemetry
from app.auth.router import router as auth_router
from app.wardrobe.router import router as wardrobe_router
from app.media.router import router as media_router
from app.wear_tracking.router import router as wear_router
from app.insights.router import router as insights_router
from app.recommendations.router import router as recommendation_router
from app.recommendations.preferences import router as preference_router
from app.recommendations.jobs import router as jobs_router
from app.recommendations.remodel import router as remodel_router
settings=get_settings();configure_logging(settings.log_level)
if settings.sentry_dsn:sentry_sdk.init(dsn=settings.sentry_dsn,send_default_pii=False,traces_sample_rate=0.0)
app=FastAPI(title="Flagship Wardrobe API",version="0.1.0")
app.add_middleware(TrustedHostMiddleware,allowed_hosts=settings.allowed_hosts)
app.add_middleware(CORSMiddleware,allow_origins=settings.cors_origins,allow_credentials=True,allow_methods=["GET","POST","PATCH","PUT","DELETE","OPTIONS"],allow_headers=["Authorization","Content-Type","Idempotency-Key","X-Dev-User","X-Request-ID"])
app.add_middleware(RequestContextMiddleware)
configure_telemetry(app,"wardrobe-api",settings.otel_exporter_otlp_endpoint)
app.include_router(auth_router,prefix="/api");app.include_router(wardrobe_router,prefix="/api");app.include_router(media_router,prefix="/api");app.include_router(wear_router,prefix="/api");app.include_router(insights_router,prefix="/api");app.include_router(recommendation_router,prefix="/api");app.include_router(preference_router,prefix="/api");app.include_router(jobs_router,prefix="/api");app.include_router(remodel_router,prefix="/api")
@app.exception_handler(Exception)
async def unhandled(request:Request,exc:Exception):return JSONResponse(status_code=500,content={"detail":"internal server error","request_id":getattr(request.state,"request_id",None)})
@app.get("/health",tags=["system"])
async def health()->dict[str,str]:return {"status":"ok"}
@app.get("/ready",tags=["system"])
async def ready(db:AsyncSession=Depends(get_db))->dict[str,str]:
    try:await db.execute(text("select 1"))
    except Exception as exc:raise HTTPException(status_code=503,detail="database unavailable") from exc
    return {"status":"ready"}
