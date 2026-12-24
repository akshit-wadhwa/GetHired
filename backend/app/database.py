from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase
from app.config import get_settings

settings = get_settings()

connect_args = {}
if settings.database_url.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_async_engine(
    settings.database_url,
    echo=False,
    future=True,
    connect_args=connect_args,
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


class Base(DeclarativeBase):
    pass


async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


async def init_db() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        # Lightweight SQLite column migration for stipend_or_salary
        if settings.database_url.startswith("sqlite"):
            res = await conn.exec_driver_sql("PRAGMA table_info(opportunities)")
            cols = {row[1] for row in res.fetchall()}
            if "stipend_or_salary" not in cols:
                await conn.exec_driver_sql(
                    "ALTER TABLE opportunities ADD COLUMN stipend_or_salary VARCHAR(120)"
                )
            if "stipend_min_inr" not in cols:
                await conn.exec_driver_sql(
                    "ALTER TABLE opportunities ADD COLUMN stipend_min_inr INTEGER"
                )
