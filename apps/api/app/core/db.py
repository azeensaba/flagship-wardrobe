from sqlalchemy.ext.asyncio import AsyncEngine,AsyncSession,async_sessionmaker,create_async_engine
from .config import get_settings
settings=get_settings()
engine:AsyncEngine=create_async_engine(settings.database_url,pool_pre_ping=True,pool_size=10,max_overflow=20)
SessionLocal=async_sessionmaker(engine,expire_on_commit=False,class_=AsyncSession)
