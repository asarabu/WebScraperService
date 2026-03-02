from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from app.core.config import settings

# For aioodbc with SQL Server, we need to pass the connection string directly
# without URL encoding the entire DSN
DATABASE_URL = f"mssql+aioodbc:///?odbc_connect={settings.MSSQL_DSN}"

print(f"\n=== DATABASE CONNECTION INFO ===")
print(f"Raw DSN: {settings.MSSQL_DSN}")
print(f"Database URL: {DATABASE_URL}")
print(f"================================\n")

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

from typing import AsyncGenerator

async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        yield session
