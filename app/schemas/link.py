from pydantic import BaseModel

class LinkOut(BaseModel):
    id: int
    from_page_id: int
    to_url: str
    anchor_text: str | None
    is_internal: bool