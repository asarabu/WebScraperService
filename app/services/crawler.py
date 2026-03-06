import asyncio
import hashlib
import logging
from dataclasses import dataclass
from urllib.parse import urlparse
from sqlalchemy.exc import DBAPIError

from app.services.fetcher import Fetcher
from app.services.parser import extract_page
from app.repositories.page_repo import PageRepository
from app.repositories.link_repo import LinkRepository
from app.db.session import AsyncSessionLocal

logger = logging.getLogger("crawler")

@dataclass(frozen=True)
class CrawlJob:
    url: str
    depth: int

class CrawlerService:
    def __init__(
        self,
        fetcher: Fetcher,
        politeness_delay_seconds: float,
        max_concurrency: int,
    ):
        self.fetcher = fetcher
        self.politeness_delay = politeness_delay_seconds
        self.semaphore = asyncio.Semaphore(max_concurrency)

    @staticmethod
    def _same_domain(a: str, b: str) -> bool:
        pa = urlparse(a)
        pb = urlparse(b)
        return pa.netloc == pb.netloc and pa.scheme == pb.scheme

    async def crawl_and_store(
        self,
        *,
        start_url: str,
        max_depth: int,
        max_pages: int,
    ) -> tuple[int, int, int]:
        """
        Returns: (pages_stored, links_stored, pages_attempted)
        """
        print(f"\nCrawler.crawl_and_store called with:")
        print(f"  start_url: {start_url}")
        print(f"  max_depth: {max_depth}")
        print(f"  max_pages: {max_pages}")
        
        seen: set[str] = set()
        queue: asyncio.Queue[CrawlJob] = asyncio.Queue()

        await queue.put(CrawlJob(url=start_url, depth=0))
        seen.add(start_url)
        print(f"Added start_url to queue")

        pages_stored = 0
        links_stored = 0
        pages_attempted = 0
        counter_lock = asyncio.Lock()
        should_exit = False

        async def worker():
            nonlocal pages_stored, links_stored, pages_attempted, should_exit

            while True:
                try:
                    job = await asyncio.wait_for(queue.get(), timeout=0.5)
                except asyncio.TimeoutError:
                    if should_exit:
                        break
                    continue
                
                try:
                    print(f"\n[Worker] Processing: {job.url} (depth={job.depth})")
                    logger.info(f"Processing job: {job.url} at depth {job.depth}")
                    
                    async with counter_lock:
                        pages_attempted += 1

                    if job.depth > max_depth:
                        logger.info(f"Skipping {job.url} - depth {job.depth} > max {max_depth}")
                        continue

                    async with self.semaphore:
                        await asyncio.sleep(self.politeness_delay)

                        try:
                            logger.info(f"Fetching {job.url}")
                            resp = await self.fetcher.get(job.url)
                            logger.info(f"Fetched {job.url} - Status: {resp.status_code}")
                        except Exception as e:
                            logger.error(f"Fetch failed: {job.url} - {e}", exc_info=True)
                            continue

                    status_code = resp.status_code
                    html = resp.text or ""
                    logger.info(f"HTML length for {job.url}: {len(html)}")

                    parsed = extract_page(html=html, page_url=job.url, start_url=start_url)

                    content_hash = hashlib.sha256(
                        (parsed.get("main_text") or "").encode("utf-8")
                    ).hexdigest()

                    # Retry logic for deadlocks
                    max_retries = 3
                    for attempt in range(max_retries):
                        try:
                            # Create a new session for this worker
                            async with AsyncSessionLocal() as session:
                                page_repo = PageRepository(session)
                                link_repo = LinkRepository(session)
                                
                                print(f"[Worker] Storing page {job.url}")
                                logger.info(f"Storing page {job.url}")
                                page = await page_repo.upsert_page(
                                    url=job.url,
                                    title=parsed.get("title"),
                                    meta_description=parsed.get("meta_description"),
                                    main_text=parsed.get("main_text"),
                                    status_code=status_code,
                                    content_hash=content_hash,
                                )
                                print(f"[Worker] Stored page with ID {page.id}")
                                logger.info(f"Stored page {job.url} with ID {page.id}")
                                
                                async with counter_lock:
                                    pages_stored += 1

                                links = parsed.get("links", [])
                                logger.info(f"Adding {len(links)} links from {job.url}")
                                links_count = await link_repo.add_links(from_page_id=page.id, links=links)
                                async with counter_lock:
                                    links_stored += links_count
                                
                                await session.commit()
                                break  # Success, exit retry loop
                                
                        except DBAPIError as e:
                            # Check if it's a deadlock (SQL Server error 1205)
                            if "1205" in str(e) or "deadlock" in str(e).lower():
                                if attempt < max_retries - 1:
                                    wait_time = 0.1 * (2 ** attempt)  # Exponential backoff
                                    logger.warning(f"Deadlock detected for {job.url}, retrying in {wait_time}s (attempt {attempt + 1}/{max_retries})")
                                    await asyncio.sleep(wait_time)
                                    continue
                                else:
                                    logger.error(f"Deadlock persisted after {max_retries} attempts for {job.url}")
                                    raise
                            else:
                                raise

                    # Enqueue internal links for crawling
                    if job.depth < max_depth:
                        for link in links:
                            to_url = link["to_url"]
                            if not link["is_internal"]:
                                continue
                            if not self._same_domain(start_url, to_url):
                                continue
                            if to_url in seen:
                                continue
                            if len(seen) >= max_pages:
                                continue
                            seen.add(to_url)
                            await queue.put(CrawlJob(url=to_url, depth=job.depth + 1))
                
                except Exception as e:
                    print(f"[Worker] ERROR: {e}")
                    logger.error(f"Worker error processing {job.url}: {e}", exc_info=True)
                finally:
                    queue.task_done()

        worker_count = min(8, self.semaphore._value)
        tasks = [asyncio.create_task(worker()) for _ in range(worker_count)]

        await queue.join()

        should_exit = True
        await asyncio.gather(*tasks, return_exceptions=True)

        return pages_stored, links_stored, pages_attempted