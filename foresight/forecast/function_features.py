"""Function-level features: code shape, call-graph position, history, file context.

Rows are (project, cutoff, path, function). Everything at cutoff T comes from
the last commit before T, harnesses that existed before T, and security fixes
whose OSV record was published before T. Labels: the function was changed by a
security fix committed in [T, T + horizon).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..code.graph import GRAPH_FEATURES, short_name
from .features import DAY, DECAY_DAYS, FEATURE_COLUMNS

CODE_METRICS = [
    "loc", "n_params", "cyclomatic", "max_nesting", "n_loops", "n_calls", "n_mem_calls",
    "n_subscripts", "n_ptr_ops", "n_casts", "n_gotos", "is_static",
]
DENSITY = ["n_subscripts", "n_ptr_ops", "n_mem_calls", "n_casts", "n_calls"]
HISTORY = ["fn_sec_fixes_all", "fn_sec_decay", "name_sec_fixes_all", "fn_days_since_fix"]
RELATIVE = ["loc", "cyclomatic", "fan_in", "pagerank", "n_subscripts", "n_ptr_ops"]

FILE_COLUMNS = [f"f_{c}" for c in FEATURE_COLUMNS]
FUNCTION_FEATURES = (
    CODE_METRICS + [f"{c}_per_loc" for c in DENSITY] + GRAPH_FEATURES + HISTORY
    + [f"pct_fn_{c}" for c in RELATIVE] + ["fns_in_file"] + FILE_COLUMNS
)


def function_fix_table(fix_map: pd.DataFrame, fixes: pd.DataFrame) -> pd.DataFrame:
    """fix_map (sha, path, name, side) + per-commit fix_ts/known_ts from the file-level fixes."""
    times = fixes.groupby("sha", as_index=False).agg(fix_ts=("fix_ts", "min"), known_ts=("known_ts", "min"))
    return fix_map.merge(times, on="sha", how="inner")


def build_function_features(
    inv: pd.DataFrame,
    graph: pd.DataFrame,
    file_feats: pd.DataFrame,
    fn_fixes: pd.DataFrame,
    cutoff: pd.Timestamp,
    horizon_days: int = 90,
) -> pd.DataFrame:
    """One row per (path, function) among non-harness functions in `inv`."""
    df = pd.concat([inv.reset_index(drop=True), graph.reset_index(drop=True)], axis=1)
    df = df[~df["is_harness_file"].astype(bool)]
    if not file_feats.empty:
        df = df[df["path"].isin(set(file_feats["file"]))]
    if df.empty:
        return pd.DataFrame()
    # One row per (path, name): overloads and #ifdef variants merged, keeping the largest body.
    df = df.sort_values("loc", ascending=False).drop_duplicates(["path", "name"]).copy()
    df["is_static"] = df["is_static"].astype(int)
    for c in DENSITY:
        df[f"{c}_per_loc"] = df[c] / df["loc"].clip(lower=1)
    df["fns_in_file"] = df.groupby("path")["name"].transform("size")

    known = fn_fixes[(fn_fixes["known_ts"] < cutoff) & (fn_fixes["fix_ts"] < cutoff)]
    known = known.assign(age=(cutoff - known["fix_ts"]) / DAY)
    known = known.assign(w=np.exp(-known["age"] / DECAY_DAYS))
    by_fn = known.groupby(["path", "name"]).agg(
        fn_sec_fixes_all=("sha", "nunique"), fn_sec_decay=("w", "sum"), fn_days_since_fix=("age", "min"))
    df = df.join(by_fn, on=["path", "name"])
    by_name = known.assign(short=known["name"].map(short_name)).groupby("short")["sha"].nunique()
    df["name_sec_fixes_all"] = df["name"].map(short_name).map(by_name)
    df[["fn_sec_fixes_all", "fn_sec_decay", "name_sec_fixes_all"]] = (
        df[["fn_sec_fixes_all", "fn_sec_decay", "name_sec_fixes_all"]].fillna(0.0))
    df["fn_days_since_fix"] = df["fn_days_since_fix"].fillna(10_000.0)

    for c in RELATIVE:
        df[f"pct_fn_{c}"] = df[c].rank(pct=True)

    ff = file_feats.drop(columns=["label"], errors="ignore").set_index("file")[FEATURE_COLUMNS]
    ff.columns = FILE_COLUMNS
    df = df.join(ff, on="path")

    end = cutoff + pd.Timedelta(days=horizon_days)
    future = fn_fixes[(fn_fixes["fix_ts"] >= cutoff) & (fn_fixes["fix_ts"] < end)]
    hit = set(zip(future["path"], future["name"]))
    df["label"] = [int((p, n) in hit) for p, n in zip(df["path"], df["name"])]
    keep = ["path", "name", "start", *FUNCTION_FEATURES, "label"]
    return df[keep].reset_index(drop=True)
