"""Saving scraped vacancies to CSV snapshots (one file per day)."""

import csv
from datetime import date
from pathlib import Path

import config
from scraping.models import Vacancy


def snapshot_path(day: date, directory: Path = config.RAW_DATA_DIR) -> Path:
    return directory / f"{config.VACANCIES_FILE_PREFIX}{day.strftime(config.DATE_FORMAT)}.csv"


def save_vacancies(
    vacancies: list[Vacancy],
    day: date | None = None,
    directory: Path = config.RAW_DATA_DIR,
) -> Path:
    path = snapshot_path(day or date.today(), directory)
    path.parent.mkdir(parents=True, exist_ok=True)
    # utf-8-sig so the file also opens correctly in Excel
    with path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=Vacancy.field_names())
        writer.writeheader()
        for vacancy in vacancies:
            writer.writerow(vacancy.to_dict())
    return path
