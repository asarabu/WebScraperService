from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from app.models.page import Page
import logging

logger = logging.getLogger(__name__)

class PageRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def upsert_page(self, *, url: str, title: str | None, meta_description: str | None,
                          main_text: str | None, status_code: int | None, content_hash: str | None) -> Page:
        # Use UPDLOCK hint to prevent race conditions
        result = await self.session.execute(
            select(Page).where(Page.url == url).with_for_update()
        )
        page = result.scalar_one_or_none()

        if page is None:
            page = Page(
                url=url,
                title=title,
                meta_description=meta_description,
                main_text=main_text,
                status_code=status_code,
                content_hash=content_hash,
            )
            self.session.add(page)
            try:
                await self.session.flush()
            except IntegrityError:
                # Another worker inserted it, rollback and retry read
                await self.session.rollback()
                result = await self.session.execute(select(Page).where(Page.url == url))
                page = result.scalar_one_or_none()
                if page is None:
                    raise  # Unexpected, re-raise
                logger.info(f"Concurrent insert detected for {url}, using existing page")
            return page

        page.title = title
        page.meta_description = meta_description
        page.main_text = main_text
        page.status_code = status_code
        page.content_hash = content_hash
        await self.session.flush()
        return page

    async def list_pages(self, limit: int = 50, offset: int = 0) -> list[Page]:
        result = await self.session.execute(select(Page).offset(offset).limit(limit))
        return list(result.scalars().all())

    async def get_page(self, page_id: int) -> Page | None:
        result = await self.session.execute(select(Page).where(Page.id == page_id))
        return result.scalar_one_or_none()

    async def get_page_by_url(self, url: str) -> Page | None:
        result = await self.session.execute(select(Page).where(Page.url == url))
        return result.scalar_one_or_none()