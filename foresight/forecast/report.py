"""Report helpers: per-project breakdown and calibration plot."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from .metrics import calibration_table, recall_at_top


def per_project(preds: pd.DataFrame, cols: list[str], frac: float = 0.05) -> pd.DataFrame:
    """Top-`frac` recall per project (ranked within each forecast) for each model."""
    rows = []
    for proj, g in preds.groupby("project"):
        row = {"project": proj, "positives": int(g["label"].sum()), "files_per_cutoff": int(len(g) / g["cutoff"].nunique())}
        for c in cols:
            row[c] = recall_at_top(g, c, frac) if row["positives"] else np.nan
        row["best"] = max(cols, key=lambda c: -1 if np.isnan(row[c]) else row[c]) if row["positives"] else ""
        rows.append(row)
    return pd.DataFrame(rows).sort_values("positives", ascending=False)


def calibration_plot(preds: pd.DataFrame, models: dict[str, str], path: Path, bins: int = 10) -> str:
    """Reliability diagram (log-log, quantile bins). Returns a markdown line linking it."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return "_(calibration plot skipped: matplotlib not installed)_"
    fig, ax = plt.subplots(figsize=(5, 5), dpi=150)
    lo = 1e-5
    for col, label in models.items():
        t = calibration_table(preds, col, bins)
        ax.plot(t["mean_forecast"].clip(lower=lo), t["observed_rate"].clip(lower=lo), "o-", label=label)
    ax.plot([lo, 1], [lo, 1], "--", color="grey", lw=1, label="perfect calibration")
    ax.set(xscale="log", yscale="log", xlim=(lo, 0.2), ylim=(lo, 0.2),
           xlabel="forecast probability (decile mean)", ylabel="observed fix rate",
           title="Calibration, walk-forward backtest")
    ax.legend(fontsize=8, loc="upper left")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
    return f"![Calibration plot]({path.name})"
