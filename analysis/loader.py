"""Loading vacancies snapshots produced by the scraping part."""

from datetime import date, datetime
from pathlib import Path

import pandas as pd

import config


def snapshot_date(path: Path) -> date:
    stem = path.stem.removeprefix(config.VACANCIES_FILE_PREFIX)
    return datetime.strptime(stem, config.DATE_FORMAT).date()


def list_snapshots(directory: Path = config.RAW_DATA_DIR) -> list[Path]:
    paths = []
    for path in directory.glob(f"{config.VACANCIES_FILE_PREFIX}*.csv"):
        try:
            snapshot_date(path)
        except ValueError:
            continue
        paths.append(path)
    return sorted(paths, key=snapshot_date)


def latest_snapshot(directory: Path = config.RAW_DATA_DIR) -> Path:
    snapshots = list_snapshots(directory)
    if not snapshots:
        raise FileNotFoundError(
            f"No vacancies snapshots in {directory}. Run `python scrape.py` first."
        )
    return snapshots[-1]


def load_vacancies(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, encoding="utf-8-sig", dtype=str, keep_default_na=False)
    df["text"] = df["title"] + "\n" + df["description"]
    return df
