from pydantic import BaseModel

class PageOut(BaseModel):
    id: int
    url: str
    title: str | None
    meta_description: str | None
    status_code: int | None

class PageDetail(PageOut):
    main_text: str | None