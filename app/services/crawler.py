import asyncio
import hashlib
import logging
from dataclasses import dataclass
from urllib.parse import urlparse

from app.services.fetcher import Fetcher
from app.services.parser import extract_page
from app.repositories.page_repo import PageRepository
from app.repositories.link_repo import LinkRepository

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
        page_repo: PageRepository,
        link_repo: LinkRepository,
    ) -> tuple[int, int, int]:
        """
        Returns: (pages_stored, links_stored, pages_attempted)
        """
        seen: set[str] = set()
        queue: asyncio.Queue[CrawlJob] = asyncio.Queue()

        await queue.put(CrawlJob(url=start_url, depth=0))
        seen.add(start_url)

        pages_stored = 0
        links_stored = 0
        pages_attempted = 0

        async def worker():
            nonlocal pages_stored, links_stored, pages_attempted

            while True:
                job = await queue.get()
                try:
                    pages_attempted += 1

                    if job.depth > max_depth:
                        continue

                    async with self.semaphore:
                        # Politeness delay (still recommended)
                        await asyncio.sleep(self.politeness_delay)

                        try:
                            resp = await self.fetcher.get(job.url)
                        except Exception as e:
                            logger.warning("Fetch failed: %s (%s)", job.url, e)
                            continue

                    status_code = resp.status_code
                    html = resp.text or ""

                    parsed = extract_page(html=html, page_url=job.url, start_url=start_url)

                    content_hash = hashlib.sha256(
                        (parsed.get("main_text") or "").encode("utf-8")
                    ).hexdigest()

                    page = await page_repo.upsert_page(
                        url=job.url,
                        title=parsed.get("title"),
                        meta_description=parsed.get("meta_description"),
                        main_text=parsed.get("main_text"),
                        status_code=status_code,
                        content_hash=content_hash,
                    )
                    pages_stored += 1

                    links = parsed.get("links", [])
                    links_stored += await link_repo.add_links(from_page_id=page.id, links=links)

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

                finally:
                    queue.task_done()

        worker_count = min(8, self.semaphore._value)
        tasks = [asyncio.create_task(worker()) for _ in range(worker_count)]

        await queue.join()

        for t in tasks:
            t.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)

        return pages_stored, links_stored, pages_attempted