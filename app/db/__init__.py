from app.db.session import engine
from app.models.base import Base

async def init_db() -> None:
    async with engine.begin() as conn:
        # If tables already exist (SSMS script), you can skip this.
        # await conn.run_sync(Base.metadata.create_all)
        pass