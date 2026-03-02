from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session
from app.repositories.page_repo import PageRepository
from app.repositories.link_repo import LinkRepository

def get_page_repo(session: AsyncSession = Depends(get_db_session)) -> PageRepository:
    return PageRepository(session)

def get_link_repo(session: AsyncSession = Depends(get_db_session)) -> LinkRepository:
    return LinkRepository(session)
