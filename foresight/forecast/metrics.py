"""Scoring rules for probabilistic forecasts."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, brier_score_loss


def recall_at_top(df: pd.DataFrame, score_col: str, frac: float) -> float:
    """Share of all positive files found in each project's top `frac` of files by score.

    Ranking is per project and per forecast date (cutoff), because a defender
    works on one codebase at a time and acts on one forecast at a time.
    """
    keys = ["project", "cutoff"] if "cutoff" in df.columns else ["project"]
    hits = total = 0
    for _, g in df.groupby(keys):
        k = max(1, int(np.ceil(frac * len(g))))
        top = g.nlargest(k, score_col)
        hits += int(top["label"].sum())
        total += int(g["label"].sum())
    return hits / total if total else float("nan")


def score(df: pd.DataFrame, prob_col: str) -> dict[str, float]:
    """Brier score, average precision, and recall in the top 1% and 5% of files."""
    y, p = df["label"].to_numpy(), df[prob_col].to_numpy()
    return {
        "brier": brier_score_loss(y, p),
        "avg_precision": average_precision_score(y, p) if y.any() else float("nan"),
        "recall_top1pct": recall_at_top(df, prob_col, 0.01),
        "recall_top5pct": recall_at_top(df, prob_col, 0.05),
        "positives": int(y.sum()),
        "files": int(len(y)),
    }


def calibration_table(df: pd.DataFrame, prob_col: str, bins: int = 10) -> pd.DataFrame:
    """Mean forecast vs observed rate in quantile bins of the forecast."""
    q = pd.qcut(df[prob_col].rank(method="first"), bins, labels=False)
    return (
        df.assign(bin=q)
        .groupby("bin")
        .agg(mean_forecast=(prob_col, "mean"), observed_rate=("label", "mean"), n=("label", "size"))
    )
