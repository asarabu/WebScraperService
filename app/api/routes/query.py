from fastapi import APIRouter, Depends, HTTPException
from app.api.deps import get_page_repo, get_link_repo
from app.repositories.page_repo import PageRepository
from app.repositories.link_repo import LinkRepository
from app.schemas.page import PageOut, PageDetail
from app.schemas.link import LinkOut

router = APIRouter(prefix="/query", tags=["query"])

@router.get("/pages", response_model=list[PageOut])
async def list_pages(limit: int = 50, offset: int = 0, repo: PageRepository = Depends(get_page_repo)):
    pages = await repo.list_pages(limit=limit, offset=offset)
    return [
        PageOut(
            id=p.id,
            url=p.url,
            title=p.title,
            meta_description=p.meta_description,
            status_code=p.status_code,
        )
        for p in pages
    ]

@router.get("/pages/{page_id}", response_model=PageDetail)
async def get_page(page_id: int, repo: PageRepository = Depends(get_page_repo)):
    page = await repo.get_page(page_id)
    if not page:
        raise HTTPException(status_code=404, detail="Page not found")
    return PageDetail(
        id=page.id,
        url=page.url,
        title=page.title,
        meta_description=page.meta_description,
        status_code=page.status_code,
        main_text=page.main_text,
    )

@router.get("/links", response_model=list[LinkOut])
async def list_links(limit: int = 50, offset: int = 0, repo: LinkRepository = Depends(get_link_repo)):
    links = await repo.list_links(limit=limit, offset=offset)
    return [
        LinkOut(
            id=l.id,
            from_page_id=l.from_page_id,
            to_url=l.to_url,
            anchor_text=l.anchor_text,
            is_internal=l.is_internal,
        )
        for l in links
    ]