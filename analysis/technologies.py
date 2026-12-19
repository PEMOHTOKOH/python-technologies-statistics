"""Counting technologies from the config in vacancy texts."""

import re

import pandas as pd

ALL_COLUMN = "all"


def compile_technology_patterns(technologies: dict[str, list[str]]) -> dict[str, re.Pattern]:
    """One regex per technology; boundaries also treat + # . as part of a word."""
    return {
        name: re.compile(
            r"(?<![\w+#.])(?:" + "|".join(patterns) + r")(?![\w+#])",
            re.IGNORECASE,
        )
        for name, patterns in technologies.items()
    }


def technology_matrix(texts: pd.Series, patterns: dict[str, re.Pattern]) -> pd.DataFrame:
    """Boolean table: rows - vacancies, columns - technologies (mentioned or not)."""
    return pd.DataFrame(
        {name: texts.map(lambda text, p=pattern: bool(p.search(text))) for name, pattern in patterns.items()},
        index=texts.index,
    )


def count_technologies(matrix: pd.DataFrame) -> pd.Series:
    """In how many vacancies each technology is mentioned, most popular first."""
    counts = matrix.sum().astype(int)
    return counts[counts > 0].sort_values(ascending=False)


def counts_by_level(matrix: pd.DataFrame, levels: pd.Series, level_order: list[str]) -> pd.DataFrame:
    """Counts per experience level + share (%) of all vacancies."""
    result = pd.DataFrame({ALL_COLUMN: matrix.sum().astype(int)})
    for level in level_order:
        mask = levels == level
        if mask.any():
            result[level] = matrix[mask].sum().astype(int)
    result["share_all_%"] = (result[ALL_COLUMN] / max(len(matrix), 1) * 100).round(1)
    result = result[result[ALL_COLUMN] > 0].sort_values(ALL_COLUMN, ascending=False)
    result.index.name = "technology"
    return result


def share_by_level(matrix: pd.DataFrame, levels: pd.Series, level_order: list[str]) -> pd.DataFrame:
    """Share (%) of vacancies of every level that mention a technology."""
    shares = {}
    for level in level_order:
        mask = levels == level
        if mask.any():
            shares[level] = matrix[mask].mean() * 100
    return pd.DataFrame(shares).round(1)
