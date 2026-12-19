"""Scraper of public Python vacancies from jobs.dou.ua.

Request plan (keeps the number of requests small):
  1. For every experience level: GET the list page (20 vacancies) and, only if
     there are more, POST to /vacancies/xhr-load/ (the "More vacancies" button).
  2. The same for the category without the experience filter (done first, it
     also gets the csrftoken cookie), to catch vacancies without experience.
  3. GET the page of every unique vacancy to read its full description,
     skipping vacancies whose description is already in the local cache.
All levels and all vacancy pages are downloaded concurrently (asyncio).
"""

import asyncio
import logging

from yarl import URL

import config
from scraping.cache import DescriptionsCache
from scraping.http_client import HttpClient
from scraping.models import Vacancy, VacancyPreview
from scraping.parsers import parse_vacancy_description, parse_vacancy_list

logger = logging.getLogger(__name__)

PAGE_SIZE = 20  # DOU shows 20 vacancies per list page / per "more" chunk


class DouScraper:
    def __init__(
        self,
        client: HttpClient,
        cache: DescriptionsCache,
        category: str = config.CATEGORY,
        experience_levels: dict[str, str] | None = None,
        base_url: str = config.BASE_URL,
    ) -> None:
        self._client = client
        self._cache = cache
        self._category = category
        self._levels = experience_levels if experience_levels is not None else config.EXPERIENCE_LEVELS
        self._origin = base_url
        self._list_url = base_url + config.VACANCIES_PATH
        self._xhr_url = base_url + config.XHR_LOAD_PATH

    async def fetch_previews(self, exp: str | None = None) -> list[VacancyPreview]:
        """All vacancies of the category for one experience filter (None = any)."""
        params = {"category": self._category}
        if exp:
            params["exp"] = exp

        html = await self._client.get_text(self._list_url, params=params)
        cards = parse_vacancy_list(html)
        previews = {preview.id: preview for preview in cards}
        loaded = len(cards)
        has_more = loaded >= PAGE_SIZE

        referer = str(URL(self._list_url).with_query(params))
        while has_more:
            try:
                data = await self._client.post_json(
                    self._xhr_url,
                    csrf_cookie="csrftoken",
                    params=params,
                    data={"count": loaded},
                    headers={
                        "Referer": referer,
                        "Origin": self._origin,
                        "X-Requested-With": "XMLHttpRequest",
                    },
                )
            except RuntimeError as error:
                logger.warning(
                    "Could not load more vacancies for exp=%s, keeping %d: %s",
                    exp or "any", len(previews), error,
                )
                break
            chunk = parse_vacancy_list(data.get("html", ""))
            loaded += len(chunk)
            new = [preview for preview in chunk if preview.id not in previews]
            previews.update((preview.id, preview) for preview in new)
            has_more = bool(new) and not data.get("last", True)

        logger.info("exp=%s: %d vacancies", exp or "any", len(previews))
        return list(previews.values())

    async def fetch_description(self, preview: VacancyPreview) -> str:
        cached = self._cache.get(preview.id)
        if cached is not None:
            return cached
        html = await self._client.get_text(preview.url)
        description = parse_vacancy_description(html) or preview.short_description
        self._cache.set(preview.id, description)
        return description

    async def collect_previews(self) -> tuple[dict[int, VacancyPreview], dict[int, str]]:
        """Return unique previews and the experience level of every vacancy."""
        # The category without filters goes first and alone: it also gets the
        # csrftoken cookie, so the parallel requests below reuse one cookie.
        all_previews = await self.fetch_previews(None)
        exps = list(self._levels)
        results = await asyncio.gather(*(self.fetch_previews(exp) for exp in exps))
        previews: dict[int, VacancyPreview] = {}
        levels: dict[int, str] = {}
        for exp, exp_previews in zip(exps, results):
            for preview in exp_previews:
                previews.setdefault(preview.id, preview)
                levels.setdefault(preview.id, self._levels[exp])
        for preview in all_previews:
            previews.setdefault(preview.id, preview)
            levels.setdefault(preview.id, config.UNSPECIFIED_LEVEL)
        return previews, levels

    async def scrape(self) -> list[Vacancy]:
        previews, levels = await self.collect_previews()
        to_download = sum(1 for vacancy_id in previews if self._cache.get(vacancy_id) is None)
        logger.info(
            "%d unique vacancies, %d descriptions to download (%d cached)",
            len(previews), to_download, len(previews) - to_download,
        )
        descriptions = await asyncio.gather(
            *(self.fetch_description(preview) for preview in previews.values()),
            return_exceptions=True,
        )
        vacancies = []
        for preview, description in zip(previews.values(), descriptions):
            if isinstance(description, BaseException):
                logger.error("Skip %s: %s", preview.url, description)
                continue
            vacancies.append(Vacancy.from_preview(preview, levels[preview.id], description))
        self._cache.save()
        return vacancies
