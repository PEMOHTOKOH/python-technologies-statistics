"""Entry point of the scraping part.

    python scrape.py              # scrape and save data/raw/vacancies_<today>.csv
    python scrape.py --no-cache   # re-download every vacancy description
"""

import argparse
import asyncio
import logging
import time

import config
from scraping.cache import DescriptionsCache
from scraping.dou_scraper import DouScraper
from scraping.http_client import HttpClient
from scraping.storage import save_vacancies


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Scrape Python vacancies from jobs.dou.ua")
    parser.add_argument("--category", default=config.CATEGORY, help="DOU category (default: %(default)s)")
    parser.add_argument("--no-cache", action="store_true", help="ignore cached descriptions")
    parser.add_argument(
        "--concurrency", type=int, default=config.MAX_CONCURRENT_REQUESTS,
        help="max parallel requests (default: %(default)s)",
    )
    return parser.parse_args()


async def run(args: argparse.Namespace) -> None:
    cache = DescriptionsCache(
        config.DESCRIPTIONS_CACHE_FILE,
        enabled=config.USE_DESCRIPTIONS_CACHE and not args.no_cache,
    )
    async with HttpClient(max_concurrency=args.concurrency) as client:
        scraper = DouScraper(client, cache, category=args.category)
        started = time.perf_counter()
        vacancies = await scraper.scrape()
        elapsed = time.perf_counter() - started

    path = save_vacancies(vacancies)
    logging.info(
        "Saved %d vacancies to %s (%d requests, %.1f s)",
        len(vacancies), path, client.requests_made, elapsed,
    )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    asyncio.run(run(parse_args()))


if __name__ == "__main__":
    main()
