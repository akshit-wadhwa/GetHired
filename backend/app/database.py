from urllib.parse import parse_qs, urlencode, urlparse, urlunparse
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase
from app.config import get_settings

settings = get_settings()

db_url = settings.database_url.strip()
if db_url.startswith("postgres://"):
    db_url = db_url.replace("postgres://", "postgresql+asyncpg://", 1)
elif db_url.startswith("postgresql://") and "+asyncpg" not in db_url:
    db_url = db_url.replace("postgresql://", "postgresql+asyncpg://", 1)

connect_args: dict = {}
if db_url.startswith("sqlite"):
    connect_args = {"check_same_thread": False}
elif "postgresql+asyncpg://" in db_url:
    # Strip query params like sslmode / channel_binding that asyncpg rejects as kwargs
    parsed = urlparse(db_url)
    qs = parse_qs(parsed.query)
    needs_ssl = "sslmode" in qs or "ssl" in qs or "neon.tech" in parsed.netloc or "supabase" in parsed.netloc
    qs.pop("sslmode", None)
    qs.pop("channel_binding", None)
    qs.pop("ssl", None)
    clean_query = urlencode(qs, doseq=True)
    db_url = urlunparse(parsed._replace(query=clean_query))
    if needs_ssl:
        connect_args = {"ssl": "require"}

engine = create_async_engine(
    db_url,
    echo=False,
    future=True,
    connect_args=connect_args,
    pool_pre_ping=True,
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


class Base(DeclarativeBase):
    pass


_db_initialized = False


async def init_db() -> None:
    global _db_initialized
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        if db_url.startswith("sqlite"):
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
    _db_initialized = True


async def get_db():
    if not _db_initialized:
        await init_db()
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
