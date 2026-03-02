from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    APP_NAME: str = "Website Scraper Service"
    START_URL: str

    MSSQL_DSN: str

    CRAWL_MAX_CONCURRENCY: int = 8
    CRAWL_MAX_PAGES: int = 150
    CRAWL_MAX_DEPTH: int = 2
    CRAWL_REQUEST_TIMEOUT_SECONDS: int = 20
    CRAWL_POLITENESS_DELAY_SECONDS: float = 0.4

    USER_AGENT: str = "MedlineScraperBot/1.0"

settings = Settings()