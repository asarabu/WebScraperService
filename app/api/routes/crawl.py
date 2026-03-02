from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.session import get_db_session
from app.api.deps import get_page_repo, get_link_repo
from app.repositories.page_repo import PageRepository
from app.repositories.link_repo import LinkRepository
from app.schemas.crawl import CrawlRequest, CrawlResult
from app.services.fetcher import Fetcher
from app.services.crawler import CrawlerService

router = APIRouter(prefix="/crawl", tags=["crawl"])

@router.post("", response_model=CrawlResult)
async def crawl(
    req: CrawlRequest,
    session: AsyncSession = Depends(get_db_session),
    page_repo: PageRepository = Depends(get_page_repo),
    link_repo: LinkRepository = Depends(get_link_repo),
):
    fetcher = Fetcher(
        user_agent=settings.USER_AGENT,
        timeout_seconds=settings.CRAWL_REQUEST_TIMEOUT_SECONDS
    )

    crawler = CrawlerService(
        fetcher=fetcher,
        politeness_delay_seconds=settings.CRAWL_POLITENESS_DELAY_SECONDS,
        max_concurrency=settings.CRAWL_MAX_CONCURRENCY,
    )

    try:
        pages_stored, links_stored, pages_attempted = await crawler.crawl_and_store(
            start_url=str(req.start_url),
            max_depth=req.max_depth,
            max_pages=req.max_pages,
            page_repo=page_repo,
            link_repo=link_repo,
        )
        await session.commit()
        return CrawlResult(
            pages_stored=pages_stored,
            links_stored=links_stored,
            pages_attempted=pages_attempted
        )
    except Exception:
        await session.rollback()
        raise
    finally:
        await fetcher.close()