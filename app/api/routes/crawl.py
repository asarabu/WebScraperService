from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
import logging

from app.core.config import settings
from app.db.session import get_db_session
from app.api.deps import get_page_repo, get_link_repo
from app.repositories.page_repo import PageRepository
from app.repositories.link_repo import LinkRepository
from app.schemas.crawl import CrawlRequest, CrawlResult
from app.services.fetcher import Fetcher
from app.services.crawler import CrawlerService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/crawl", tags=["crawl"])

@router.post("", response_model=CrawlResult)
async def crawl(
    req: CrawlRequest,
):
    print(f"\n=== CRAWL REQUEST STARTED ===")
    print(f"URL: {req.start_url}")
    print(f"Max Depth: {req.max_depth}")
    print(f"Max Pages: {req.max_pages}")
    logger.info(f"Crawl request: {req.start_url}")
    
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
        print("Starting crawler...")
        pages_stored, links_stored, pages_attempted = await crawler.crawl_and_store(
            start_url=str(req.start_url),
            max_depth=req.max_depth,
            max_pages=req.max_pages,
        )
        print(f"Crawler finished: pages_stored={pages_stored}, links_stored={links_stored}, pages_attempted={pages_attempted}")
        return CrawlResult(
            pages_stored=pages_stored,
            links_stored=links_stored,
            pages_attempted=pages_attempted
        )
    except Exception as e:
        print(f"ERROR in crawl endpoint: {e}")
        logger.error(f"Crawl error: {e}", exc_info=True)
        raise
    finally:
        print("Closing fetcher...")
        await fetcher.close()
        print("=== CRAWL REQUEST ENDED ===\n")
