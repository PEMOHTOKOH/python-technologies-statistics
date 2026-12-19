"""Salary analysis (DOU shows salaries in USD for part of vacancies)."""

import re

import pandas as pd

NUMBER_RE = re.compile(r"\d[\d\s]*\d|\d")


def parse_salary(text: str) -> float | None:
    """'$3300–3500' -> 3400, 'від $2000' -> 2000, 'до $5 000' -> 5000."""
    if not text or "$" not in text:
        return None
    numbers = [int(re.sub(r"\s", "", n)) for n in NUMBER_RE.findall(text.replace("\xa0", " "))]
    if not numbers:
        return None
    numbers = numbers[:2]
    return sum(numbers) / len(numbers)


def salary_by_level(salaries: pd.Series, levels: pd.Series, level_order: list[str]) -> pd.DataFrame:
    df = pd.DataFrame({"salary": salaries, "level": levels}).dropna()
    grouped = df.groupby("level")["salary"].agg(["median", "mean", "count"])
    order = [level for level in level_order if level in grouped.index]
    return grouped.loc[order].round(0)


def salary_by_technology(
    salaries: pd.Series, matrix: pd.DataFrame, min_count: int = 3
) -> pd.DataFrame:
    has_salary = salaries.notna()
    rows = {}
    for technology in matrix.columns:
        values = salaries[has_salary & matrix[technology]]
        if len(values) >= min_count:
            rows[technology] = {"median": values.median(), "count": len(values)}
    if not rows:
        return pd.DataFrame(columns=["median", "count"])
    return pd.DataFrame(rows).T.sort_values("median", ascending=False).round(0)
