"""Hybrid ranking: repeat offenders first, the model for everything else.

About 2% of functions have a past security fix, and they hold close to a fifth
of future fixes. A defender can trust that signal outright, so the hybrid puts
every previously fixed function ahead of every other one, orders each tier by
the model, and lets the model decide among the ~98% that have no history.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def has_history(df: pd.DataFrame, hist_col: str = "p_fnhist") -> pd.Series:
    """True where the history baseline is above its floor for that forecast.

    The history baseline is a monotone function of past fix counts, so the rows
    at each (project, cutoff) minimum are exactly the functions with no history.
    """
    keys = ["project", "cutoff"] if "cutoff" in df.columns else ["project"]
    floor = df.groupby(keys)[hist_col].transform("min")
    return df[hist_col] > floor + 1e-12


def hybrid_score(df: pd.DataFrame, model_col: str = "p_model", hist_col: str = "p_fnhist",
                 per_line: bool = False, loc_col: str = "loc") -> pd.Series:
    """Tier (has history) first, then the model score (optionally per line) within each tier."""
    m = df[model_col].to_numpy(float)
    if per_line:
        m = m / np.maximum(df[loc_col].to_numpy(float), 1)
    m = m / (1.0 + m)  # squash into [0, 1) so the tier always dominates
    # Halved into [0, 1) so score() can still compute a Brier score; it is a
    # ranking, not a probability, so only the recall columns are meaningful.
    return pd.Series((has_history(df, hist_col).to_numpy(float) + m) / 2, index=df.index)
