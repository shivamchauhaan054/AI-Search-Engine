from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from ai_orchestrator_core.config.settings import get_settings
from ai_orchestrator_core.models.sql_models import Base

settings = get_settings()

# Use a local SQLite file
DATABASE_URL = "sqlite+aiosqlite:///./products.db"

engine = create_async_engine(DATABASE_URL, echo=False)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

async def get_db():
    async with AsyncSessionLocal() as session:
        yield session

async def close_db():
    await engine.dispose()
