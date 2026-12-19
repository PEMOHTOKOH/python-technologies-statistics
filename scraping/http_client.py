"""Thin async HTTP client: concurrency limit, polite delay, retries."""

import asyncio
import logging
from types import TracebackType
from typing import Any

import aiohttp
from yarl import URL

import config

logger = logging.getLogger(__name__)

RETRY_STATUSES = {429, 500, 502, 503, 504}


class HttpClient:
    def __init__(
        self,
        max_concurrency: int = config.MAX_CONCURRENT_REQUESTS,
        delay: float = config.REQUEST_DELAY_SECONDS,
        retries: int = config.REQUEST_RETRIES,
        timeout: float = config.REQUEST_TIMEOUT_SECONDS,
        headers: dict[str, str] | None = None,
        cookie_jar_unsafe: bool = False,  # True allows cookies from IP hosts (tests)
    ) -> None:
        self._semaphore = asyncio.Semaphore(max_concurrency)
        self._delay = delay
        self._retries = retries
        self._timeout = aiohttp.ClientTimeout(total=timeout)
        self._headers = headers or config.HEADERS
        self._cookie_jar_unsafe = cookie_jar_unsafe
        self._session: aiohttp.ClientSession | None = None
        self.requests_made = 0

    async def __aenter__(self) -> "HttpClient":
        self._session = aiohttp.ClientSession(
            headers=self._headers,
            timeout=self._timeout,
            cookie_jar=aiohttp.CookieJar(unsafe=self._cookie_jar_unsafe),
        )
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        if self._session is not None:
            await self._session.close()

    @property
    def session(self) -> aiohttp.ClientSession:
        if self._session is None:
            raise RuntimeError("Use HttpClient as an async context manager")
        return self._session

    def get_cookie(self, name: str, url: str) -> str | None:
        """Value of the cookie that will actually be sent with a request to `url`."""
        morsel = self.session.cookie_jar.filter_cookies(URL(url)).get(name)
        return morsel.value if morsel else None

    def _with_csrf(self, url: str, cookie_name: str, kwargs: dict[str, Any]) -> dict[str, Any]:
        """Put the CSRF token into the form and headers right before sending.

        The token must equal the cookie sent with this very request. Reading it
        earlier is racy: a parallel response can replace the cookie meanwhile.
        """
        token = self.get_cookie(cookie_name, url)
        if not token:
            raise RuntimeError(f"No {cookie_name} cookie for {url}")
        return {
            **kwargs,
            "data": {**kwargs.get("data", {}), "csrfmiddlewaretoken": token},
            "headers": {**kwargs.get("headers", {}), "X-CSRFToken": token},
        }

    async def _request(
        self, method: str, url: str, csrf_cookie: str | None = None, **kwargs: Any
    ) -> aiohttp.ClientResponse:
        last_error: Exception | None = None
        for attempt in range(1, self._retries + 1):
            async with self._semaphore:
                await asyncio.sleep(self._delay)
                self.requests_made += 1
                try:
                    send_kwargs = self._with_csrf(url, csrf_cookie, kwargs) if csrf_cookie else kwargs
                    response = await self.session.request(method, url, **send_kwargs)
                    if response.status in RETRY_STATUSES:
                        response.release()
                        raise aiohttp.ClientResponseError(
                            response.request_info, (), status=response.status
                        )
                    response.raise_for_status()
                    await response.read()
                    return response
                except (aiohttp.ClientError, asyncio.TimeoutError) as error:
                    last_error = error
                    logger.warning(
                        "%s %s failed (attempt %d/%d): %s",
                        method, url, attempt, self._retries, error,
                    )
            await asyncio.sleep(attempt * 2)
        raise RuntimeError(f"{method} {url} failed after {self._retries} attempts") from last_error

    async def get_text(self, url: str, **kwargs: Any) -> str:
        response = await self._request("GET", url, **kwargs)
        return await response.text()

    async def post_json(self, url: str, csrf_cookie: str | None = None, **kwargs: Any) -> Any:
        """POST and decode JSON. With `csrf_cookie`, a Django CSRF token is added."""
        response = await self._request("POST", url, csrf_cookie=csrf_cookie, **kwargs)
        return await response.json(content_type=None)
