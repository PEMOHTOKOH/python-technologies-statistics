"""All charts. Every function takes data + output path and saves a PNG."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # no GUI needed, works in terminals and CI
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

BAR_COLOR = "#0072b2"
DPI = 120


def _save(fig: plt.Figure, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, dpi=DPI)
    plt.close(fig)
    return path


def bar_chart(counts: pd.Series, title: str, path: Path, ylabel: str = "vacancies") -> Path:
    fig, ax = plt.subplots(figsize=(max(8, len(counts) * 0.42), 5.5))
    bars = ax.bar(counts.index.astype(str), counts.values, color=BAR_COLOR)
    ax.bar_label(bars, fontsize=8, padding=2)
    ax.set_title(title)
    ax.set_ylabel(ylabel)
    ax.tick_params(axis="x", rotation=90)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.3)
    ax.set_axisbelow(True)
    return _save(fig, path)


def horizontal_bar_chart(values: pd.Series, title: str, path: Path, xlabel: str, labels: pd.Series | None = None) -> Path:
    values = values.sort_values()
    fig, ax = plt.subplots(figsize=(9, max(3, len(values) * 0.35)))
    bars = ax.barh(values.index.astype(str), values.values, color=BAR_COLOR)
    if labels is not None:
        ax.bar_label(bars, labels=[str(labels[i]) for i in values.index], fontsize=8, padding=3)
    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="x", alpha=0.3)
    ax.set_axisbelow(True)
    return _save(fig, path)


def heatmap(shares: pd.DataFrame, title: str, path: Path) -> Path:
    fig, ax = plt.subplots(figsize=(2.2 + 1.6 * len(shares.columns), max(4, len(shares) * 0.33)))
    image = ax.imshow(shares.values, aspect="auto", cmap="Blues", vmin=0, vmax=100)
    ax.set_xticks(range(len(shares.columns)), shares.columns, rotation=20, ha="right")
    ax.set_yticks(range(len(shares.index)), shares.index)
    for (row, col), value in pd.DataFrame(shares.values).stack().items():
        ax.text(col, row, f"{value:.0f}", ha="center", va="center", fontsize=8,
                color="white" if value > 55 else "black")
    ax.set_title(title)
    fig.colorbar(image, ax=ax, label="% of vacancies of the level")
    return _save(fig, path)


def history_chart(history: pd.DataFrame, title: str, path: Path) -> Path:
    """history: index - dates, columns - technologies, values - share %."""
    fig, ax = plt.subplots(figsize=(11, 6))
    for technology in history.columns:
        ax.plot(history.index, history[technology], marker="o", label=technology)
    ax.set_title(title)
    ax.set_ylabel("% of vacancies")
    ax.grid(alpha=0.3)
    ax.legend(loc="center left", bbox_to_anchor=(1, 0.5), fontsize=9)
    fig.autofmt_xdate()
    return _save(fig, path)
