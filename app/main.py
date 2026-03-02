from fastapi import FastAPI
from app.core.config import settings
from app.core.logging import setup_logging
from app.api.routes.crawl import router as crawl_router
from app.api.routes.query import router as query_router

setup_logging()

app = FastAPI(title=settings.APP_NAME)

app.include_router(crawl_router)
app.include_router(query_router)

@app.get("/")
def health():
    print("HEALTH CHECK CALLED")
    return {"status": "ok", "app": settings.APP_NAME, "test": "v2"}