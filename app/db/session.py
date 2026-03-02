from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from app.core.config import settings

# SQLAlchemy async URL format for aioodbc:
# mssql+aioodbc:///?odbc_connect=<urlencoded_dsn>
from urllib.parse import quote_plus

odbc_connect = quote_plus(settings.MSSQL_DSN)
DATABASE_URL = f"mssql+aioodbc:///?odbc_connect={odbc_connect}"

engine = create_async_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    echo=False,
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

async def get_db_session() -> AsyncSession:
    async with AsyncSessionLocal() as session:
        yield session