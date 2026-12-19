"""Entry point of the data analysis part.

    python analyze.py                                   # latest snapshot
    python analyze.py --file data/raw/vacancies_2026-12-20.csv

Results go to results/<snapshot date>/ (kept forever, so you can compare days),
a copy of the charts goes to results/latest/ and the trend charts built from
all days go to results/history/.
"""

import argparse
import json
import logging
import shutil
from pathlib import Path

import config
from analysis import history, plotting
from analysis.keywords import save_wordcloud, top_keywords
from analysis.loader import latest_snapshot, load_vacancies, snapshot_date
from analysis.salary import parse_salary, salary_by_level, salary_by_technology
from analysis.technologies import (
    ALL_COLUMN,
    compile_technology_patterns,
    counts_by_level,
    share_by_level,
    technology_matrix,
)

logger = logging.getLogger(__name__)

LEVEL_ORDER = [*config.EXPERIENCE_LEVELS.values(), config.UNSPECIFIED_LEVEL]


def slug(text: str) -> str:
    """'senior+ (5+ y)' -> 'senior_plus' (used in file names)."""
    name = text.split(" (")[0].replace("+", "_plus")
    return "".join(ch if ch.isalnum() else "_" for ch in name).strip("_").lower()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Analyze scraped vacancies")
    parser.add_argument("--file", type=Path, help="CSV snapshot (default: the latest one)")
    parser.add_argument("--top", type=int, default=config.TOP_TECHNOLOGIES, help="bars on charts")
    return parser.parse_args()


def analyze_technologies(df, out_dir: Path, day: str, top: int) -> tuple:
    patterns = compile_technology_patterns(config.TECHNOLOGIES)
    matrix = technology_matrix(df["text"], patterns)
    table = counts_by_level(matrix, df["experience"], LEVEL_ORDER)
    table.to_csv(out_dir / history.TECHNOLOGIES_CSV)

    plotting.bar_chart(
        table[ALL_COLUMN].head(top),
        f"Most demanded technologies: Python vacancies on DOU, {day} ({len(df)} vacancies)",
        out_dir / "technologies_all.png",
    )
    for level in LEVEL_ORDER:
        if level not in table.columns:
            continue
        level_count = int((df["experience"] == level).sum())
        counts = table[level].sort_values(ascending=False)
        counts = counts[counts > 0].head(top)
        if counts.empty:
            continue
        plotting.bar_chart(
            counts,
            f"Technologies for {level}: {day} ({level_count} vacancies)",
            out_dir / f"technologies_{slug(level)}.png",
        )

    shares = share_by_level(matrix, df["experience"], [lvl for lvl in LEVEL_ORDER if lvl != config.UNSPECIFIED_LEVEL])
    if not shares.empty:
        top_techs = table.index[:20]
        plotting.heatmap(
            shares.loc[top_techs],
            f"Share of vacancies mentioning a technology, by experience ({day})",
            out_dir / "technologies_by_level_heatmap.png",
        )
    return matrix, table


def analyze_keywords(df, out_dir: Path, day: str) -> None:
    keywords = top_keywords(df["text"], config.KEYWORD_EXTRA_STOPWORDS, top=config.TOP_KEYWORDS)
    keywords.rename_axis("word").to_csv(out_dir / "keywords.csv")
    plotting.bar_chart(
        keywords,
        f"Most frequent technical words (no technologies config), {day}",
        out_dir / "keywords.png",
    )
    if not save_wordcloud(keywords, out_dir / "wordcloud.png"):
        logger.info("`wordcloud` is not installed, skipping wordcloud.png")


def analyze_salaries(df, matrix, out_dir: Path, day: str) -> dict:
    salaries = df["salary"].map(parse_salary)
    by_level = salary_by_level(salaries, df["experience"], LEVEL_ORDER)
    by_tech = salary_by_technology(salaries, matrix, config.MIN_VACANCIES_FOR_SALARY)
    by_level.to_csv(out_dir / "salary_by_level.csv")
    by_tech.to_csv(out_dir / "salary_by_technology.csv", index_label="technology")
    if not by_level.empty:
        plotting.horizontal_bar_chart(
            by_level["median"], f"Median salary by experience, USD ({day})",
            out_dir / "salary_by_level.png", "USD / month",
            labels=by_level["count"].astype(int).map(lambda c: f"n={c}"),
        )
    if not by_tech.empty:
        top = by_tech.head(25)
        plotting.horizontal_bar_chart(
            top["median"], f"Median salary of vacancies mentioning a technology, USD ({day})",
            out_dir / "salary_by_technology.png", "USD / month",
            labels=top["count"].astype(int).map(lambda c: f"n={c}"),
        )
    return {"vacancies_with_salary": int(salaries.notna().sum())}


def build_history() -> None:
    data = history.load_history(config.RESULTS_DIR)
    if data.empty:
        return
    config.HISTORY_DIR.mkdir(parents=True, exist_ok=True)
    data.to_csv(config.HISTORY_DIR / "technologies_history.csv", index_label="date")
    history.trend_table(data).to_csv(config.HISTORY_DIR / "technologies_trend.csv")
    plotting.history_chart(
        history.top_columns(data, config.HISTORY_TOP_TECHNOLOGIES),
        f"Technologies popularity over time ({len(data)} snapshots)",
        config.HISTORY_DIR / "technologies_history.png",
    )


def copy_to_latest(out_dir: Path) -> None:
    latest = config.LATEST_RESULTS_DIR
    latest.mkdir(parents=True, exist_ok=True)
    for old in latest.glob("*"):
        if old.is_file():
            old.unlink()
    for file in out_dir.iterdir():
        shutil.copy2(file, latest / file.name)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    args = parse_args()
    path = args.file or latest_snapshot()
    day = snapshot_date(path).strftime(config.DATE_FORMAT)
    df = load_vacancies(path)
    out_dir = config.RESULTS_DIR / day
    out_dir.mkdir(parents=True, exist_ok=True)
    logger.info("Analyzing %d vacancies from %s", len(df), path)

    matrix, table = analyze_technologies(df, out_dir, day, args.top)
    analyze_keywords(df, out_dir, day)
    salary_summary = analyze_salaries(df, matrix, out_dir, day)

    summary = {
        "date": day,
        "source": path.name,
        "vacancies": len(df),
        "by_experience": df["experience"].value_counts().to_dict(),
        "top_technologies": table[ALL_COLUMN].head(10).to_dict(),
        **salary_summary,
    }
    (out_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    copy_to_latest(out_dir)
    build_history()
    logger.info("Results saved to %s", out_dir)


if __name__ == "__main__":
    main()
