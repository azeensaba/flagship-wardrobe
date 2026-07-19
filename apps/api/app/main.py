from fastapi import FastAPI,Depends,HTTPException
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.deps import get_db
from app.auth.router import router as auth_router
from app.wardrobe.router import router as wardrobe_router
app=FastAPI(title="Flagship Wardrobe API",version="0.1.0")
app.include_router(auth_router,prefix="/api")
app.include_router(wardrobe_router,prefix="/api")
@app.get("/health",tags=["system"])
async def health()->dict[str,str]:return {"status":"ok"}
@app.get("/ready",tags=["system"])
async def ready(db:AsyncSession=Depends(get_db))->dict[str,str]:
    try:await db.execute(text("select 1"))
    except Exception as exc:raise HTTPException(status_code=503,detail="database unavailable") from exc
    return {"status":"ready"}
