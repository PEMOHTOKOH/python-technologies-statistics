"""Technology popularity over time, built from the stored daily results."""

from datetime import datetime
from pathlib import Path

import pandas as pd

import config

TECHNOLOGIES_CSV = "technologies.csv"
SHARE_COLUMN = "share_all_%"


def load_history(results_dir: Path = config.RESULTS_DIR) -> pd.DataFrame:
    """Rows - dates, columns - technologies, values - share (%) of vacancies."""
    series = {}
    for csv_path in results_dir.glob(f"*/{TECHNOLOGIES_CSV}"):
        try:
            day = datetime.strptime(csv_path.parent.name, config.DATE_FORMAT).date()
        except ValueError:  # results/latest, results/history
            continue
        df = pd.read_csv(csv_path, index_col="technology")
        series[pd.Timestamp(day)] = df[SHARE_COLUMN]
    if not series:
        return pd.DataFrame()
    return pd.DataFrame(series).T.sort_index().fillna(0)


def trend_table(history: pd.DataFrame) -> pd.DataFrame:
    """Share at the first and the last date and the change between them."""
    first, last = history.iloc[0], history.iloc[-1]
    table = pd.DataFrame({
        f"{history.index[0]:%Y-%m-%d}": first,
        f"{history.index[-1]:%Y-%m-%d}": last,
        "change_pp": (last - first).round(1),
    })
    table.index.name = "technology"
    return table.sort_values("change_pp", ascending=False)


def top_columns(history: pd.DataFrame, top: int) -> pd.DataFrame:
    latest = history.iloc[-1].sort_values(ascending=False)
    return history[latest.index[:top]]
