"""Scoring rules for probabilistic forecasts."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, brier_score_loss


TIEBREAK_SEED = 12345


def _top_k(g: pd.DataFrame, score_col: str, k: int) -> pd.DataFrame:
    """Top k rows by score with ties broken at random (seeded), never by row order.

    Baselines like "past fix count" give most rows the same score; breaking
    those ties by row order silently adds whatever the rows are sorted by.
    """
    u = np.random.default_rng(TIEBREAK_SEED + len(g)).random(len(g))
    order = np.lexsort((u, -g[score_col].to_numpy()))
    return g.iloc[order[:k]]


def recall_at_top(df: pd.DataFrame, score_col: str, frac: float) -> float:
    """Share of all positive files found in each project's top `frac` of files by score.

    Ranking is per project and per forecast date (cutoff), because a defender
    works on one codebase at a time and acts on one forecast at a time.
    """
    keys = ["project", "cutoff"] if "cutoff" in df.columns else ["project"]
    hits = total = 0
    for _, g in df.groupby(keys):
        k = max(1, int(np.ceil(frac * len(g))))
        top = _top_k(g, score_col, k)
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


def topk_hits(df: pd.DataFrame, score_col: str, frac: float) -> pd.DataFrame:
    """Per (project, cutoff) group: positives in the top `frac` by score, and all positives."""
    keys = ["project", "cutoff"] if "cutoff" in df.columns else ["project"]
    rows = []
    for key, g in df.groupby(keys):
        k = max(1, int(np.ceil(frac * len(g))))
        rows.append((key, int(_top_k(g, score_col, k)["label"].sum()), int(g["label"].sum())))
    return pd.DataFrame(rows, columns=["group", "hits", "positives"])


def _effort_top(g: pd.DataFrame, score_col: str, frac: float, effort_col: str) -> pd.DataFrame:
    """Rows a reviewer reads, in score order, before spending `frac` of the group's
    total effort (e.g. lines of code). Always reads at least the first row."""
    u = np.random.default_rng(TIEBREAK_SEED + len(g)).random(len(g))
    order = np.lexsort((u, -g[score_col].to_numpy()))
    cost = np.maximum(g[effort_col].to_numpy(float)[order], 0)
    budget = frac * cost.sum()
    n = max(1, int(np.searchsorted(np.cumsum(cost), budget, side="right")))
    return g.iloc[order[:n]]


def effort_hits(df: pd.DataFrame, score_col: str, frac: float, effort_col: str = "loc") -> pd.DataFrame:
    """Per (project, cutoff) group: positives found within `frac` of the code by
    `effort_col`, and all positives."""
    keys = ["project", "cutoff"] if "cutoff" in df.columns else ["project"]
    rows = []
    for key, g in df.groupby(keys):
        top = _effort_top(g, score_col, frac, effort_col)
        rows.append((key, int(top["label"].sum()), int(g["label"].sum())))
    return pd.DataFrame(rows, columns=["group", "hits", "positives"])


def recall_at_effort(df: pd.DataFrame, score_col: str, frac: float, effort_col: str = "loc") -> float:
    """Share of positives found after reading `frac` of each project's lines of
    code in score order. Unlike top-k recall, ranking big functions first is not
    free: they spend the review budget faster."""
    h = effort_hits(df, score_col, frac, effort_col)
    tot = h["positives"].sum()
    return h["hits"].sum() / tot if tot else float("nan")


def bootstrap_recall_diff(
    df: pd.DataFrame, a: str, b: str, frac: float = 0.01, n: int = 2000, seed: int = 0,
    effort_col: str | None = None,
) -> dict[str, float]:
    """Top-`frac` recall of `a` minus `b`, with a 95% interval from resampling
    (project, cutoff) groups. Groups, not files, are the independent units: files
    in one forecast share a codebase and a quarter. With `effort_col`, `frac` is a
    share of that effort (e.g. lines read) instead of a share of rows."""
    if effort_col:
        ha, hb = effort_hits(df, a, frac, effort_col), effort_hits(df, b, frac, effort_col)
    else:
        ha, hb = topk_hits(df, a, frac), topk_hits(df, b, frac)
    pos = ha["positives"].to_numpy()
    da, db = ha["hits"].to_numpy(), hb["hits"].to_numpy()
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(pos), size=(n, len(pos)))
    tot = pos[idx].sum(axis=1)
    diffs = (da[idx].sum(axis=1) - db[idx].sum(axis=1)) / np.maximum(tot, 1)
    point = (da.sum() - db.sum()) / max(pos.sum(), 1)
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    return {"diff": point, "ci_low": lo, "ci_high": hi, "p_a_better": float((diffs > 0).mean())}
