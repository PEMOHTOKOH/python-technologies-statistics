"""End-to-end test of the scraper against a local fake DOU server (no internet)."""

import asyncio
import itertools
from pathlib import Path

import pytest
from aiohttp import web

import config
from scraping.cache import DescriptionsCache
from scraping.dou_scraper import DouScraper
from scraping.http_client import HttpClient

FIXTURES = Path(__file__).parent / "fixtures"


def card(vacancy_id: int, title: str, salary: str = "") -> str:
    salary_html = f'<span class="salary">{salary}</span>' if salary else ""
    return (
        f'<li class="l-vacancy"><div class="date">1 грудня</div><div class="title">'
        f'<a class="vt" href="{{base}}/companies/c/vacancies/{vacancy_id}/">{title}</a> '
        f'<strong>в <a class="company" href="#">Company {vacancy_id}</a></strong>{salary_html}'
        f'<span class="cities"> Київ</span></div><div class="sh-info">short {vacancy_id}</div></li>'
    )


# exp -> vacancy ids; "any" (no exp) contains all of them + one without experience
DATA = {
    "0-1": [1, 2],
    "1-3": list(range(10, 35)),  # 25 -> needs "load more"
    "any": [1, 2, *range(10, 35), 99],
}


def make_app(stats: dict, rotate_every_get: bool = True, break_xhr: bool = False) -> web.Application:
    tokens = itertools.count(1)

    async def vacancies(request: web.Request) -> web.Response:
        stats["get_list"] += 1
        exp = request.query.get("exp", "any")
        # different response times make parallel responses overwrite the cookie
        await asyncio.sleep({"any": 0.05, "0-1": 0.0, "1-3": 0.03}.get(exp, 0.01))
        ids = DATA.get(exp, [])
        base = f"http://{request.host}"
        html = "<ul>" + "".join(card(i, f"Python dev {i}", "$1000–2000" if i % 2 else "") for i in ids[:20]) + "</ul>"
        response = web.Response(text=html.replace("{base}", base), content_type="text/html")
        if rotate_every_get or "csrftoken" not in request.cookies:
            response.set_cookie("csrftoken", f"token{next(tokens)}")
        return response

    async def xhr_load(request: web.Request) -> web.Response:
        stats["post_more"] += 1
        form = await request.post()
        cookie = request.cookies.get("csrftoken")
        # like Django: the token must match the cookie of this request
        if break_xhr or not cookie or form.get("csrfmiddlewaretoken") != cookie:
            stats["post_forbidden"] += 1
            raise web.HTTPForbidden()
        ids = DATA.get(request.query.get("exp", "any"), [])
        count = int(form["count"])
        chunk = ids[count:count + 20]
        base = f"http://{request.host}"
        html = "".join(card(i, f"Python dev {i}") for i in chunk).replace("{base}", base)
        return web.json_response({"html": html, "last": count + 20 >= len(ids), "num": count + len(chunk)})

    async def vacancy(request: web.Request) -> web.Response:
        stats["get_vacancy"] += 1
        return web.Response(text=(FIXTURES / "vacancy_page.html").read_text(encoding="utf-8"), content_type="text/html")

    app = web.Application()
    app.router.add_get("/vacancies/", vacancies)
    app.router.add_post("/vacancies/xhr-load/", xhr_load)
    app.router.add_get("/companies/c/vacancies/{id}/", vacancy)
    return app


@pytest.mark.asyncio
async def test_scrape_end_to_end(aiohttp_server, tmp_path):
    stats = {"get_list": 0, "post_more": 0, "get_vacancy": 0, "post_forbidden": 0}
    server = await aiohttp_server(make_app(stats))
    base_url = str(server.make_url("")).rstrip("/")
    levels = {"0-1": "junior", "1-3": "middle"}
    cache_path = tmp_path / "cache.json"

    async with HttpClient(delay=0.05, cookie_jar_unsafe=True) as client:
        scraper = DouScraper(client, DescriptionsCache(cache_path), experience_levels=levels, base_url=base_url)
        vacancies = await scraper.scrape()

    by_id = {v.id: v for v in vacancies}
    assert len(by_id) == 2 + 25 + 1
    assert by_id[1].experience == "junior"
    assert by_id[34].experience == "middle"  # came from the "load more" chunk
    assert by_id[99].experience == config.UNSPECIFIED_LEVEL
    assert "FastAPI" in by_id[10].description
    assert by_id[11].salary == "$1000–2000"
    # 3 list pages, "more" only where needed (1-3 and any), one GET per unique vacancy
    assert stats == {"get_list": 3, "post_more": 2, "get_vacancy": 28, "post_forbidden": 0}

    # second run: descriptions come from the cache, no vacancy pages requested
    async with HttpClient(delay=0.05, cookie_jar_unsafe=True) as client:
        scraper = DouScraper(client, DescriptionsCache(cache_path), experience_levels=levels, base_url=base_url)
        assert len(await scraper.scrape()) == 28
    assert stats["get_vacancy"] == 28


@pytest.mark.asyncio
async def test_failed_load_more_does_not_crash(aiohttp_server, tmp_path):
    stats = {"get_list": 0, "post_more": 0, "get_vacancy": 0, "post_forbidden": 0}
    server = await aiohttp_server(make_app(stats, break_xhr=True))
    base_url = str(server.make_url("")).rstrip("/")

    async with HttpClient(delay=0, retries=1, cookie_jar_unsafe=True) as client:
        scraper = DouScraper(
            client, DescriptionsCache(tmp_path / "c.json"),
            experience_levels={"0-1": "junior", "1-3": "middle"}, base_url=base_url,
        )
        vacancies = await scraper.scrape()

    assert stats["post_forbidden"] == 2
    assert len(vacancies) == 22  # first pages only (20 + 2 juniors from their own page)
