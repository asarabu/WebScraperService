from sqlalchemy.ext.asyncio import AsyncSession
from app.models.link import Link

class LinkRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def add_links(self, from_page_id: int, links: list[dict]) -> int:
        count = 0
        for item in links:
            self.session.add(Link(
                from_page_id=from_page_id,
                to_url=item["to_url"],
                anchor_text=item.get("anchor_text"),
                is_internal=item["is_internal"],
            ))
            count += 1
        await self.session.flush()
        return count

    async def list_links(self, limit: int = 50, offset: int = 0) -> list[Link]:
        from sqlalchemy import select
        result = await self.session.execute(select(Link).offset(offset).limit(limit))
        return list(result.scalars().all())