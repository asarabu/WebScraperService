import httpx
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

class Fetcher:
    def __init__(self, user_agent: str, timeout_seconds: int):
        self._headers = {"User-Agent": user_agent}
        self._timeout = httpx.Timeout(timeout_seconds)

        self._client = httpx.AsyncClient(
            headers=self._headers,
            timeout=self._timeout,
            follow_redirects=True,
        )

    async def close(self) -> None:
        await self._client.aclose()

    @retry(
        reraise=True,
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=0.5, min=0.5, max=6),
        retry=retry_if_exception_type((httpx.ReadTimeout, httpx.ConnectError, httpx.RemoteProtocolError)),
    )
    async def get(self, url: str) -> httpx.Response:
        return await self._client.get(url)