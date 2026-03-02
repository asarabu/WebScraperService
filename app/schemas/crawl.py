from pydantic import BaseModel, AnyHttpUrl, Field

class CrawlRequest(BaseModel):
    start_url: AnyHttpUrl
    max_depth: int = Field(2, ge=0, le=5)
    max_pages: int = Field(150, ge=1, le=5000)

class CrawlResult(BaseModel):
    pages_stored: int
    links_stored: int
    pages_attempted: int