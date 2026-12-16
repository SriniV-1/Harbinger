"""Export the known-bug rediscovery results for the app's Experiment Lab view.

Reads results/fuzz/rediscovery/<project>_ci.csv (one row per bug x arm x trial) and writes
app/data/experiment_lab.json with, per project and pooled:
  - for each arm, the share of (bug, trial) runs that had rediscovered the bug by each minute
    (a "race" curve; a run that never finds it counts as not found at every minute);
  - each arm's overall find rate with a 95% Wilson interval;
  - a paired comparison of every arm against blind fuzzing over the same bugs (sign test on
    per-bug find counts, so a bug every arm finds or none finds carries no weight);
  - the per-bug grid (found x of n per arm, fastest time) and the bug's rank in the forecast.

  python scripts/export_experiment_lab.py
"""
from __future__ import annotations

import argparse
import glob
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

ARMS = {"none": "Blind testing", "forecast": "Harbinger's top picks", "loop": "Harbinger loop",
        "loop_static": "Loop without learning (ablation)", "loop_random": "Loop without the forecast (ablation)",
        "oracle": "Perfect aim (knows the answer)"}


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def sign_test(diffs: list[float]) -> float:
    """Two-sided exact sign test p-value over non-zero paired differences."""
    pos, neg = sum(d > 0 for d in diffs), sum(d < 0 for d in diffs)
    n = pos + neg
    if n == 0:
        return 1.0
    k = min(pos, neg)
    p = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * p)


def race(d: pd.DataFrame, seconds: int, step: int = 30) -> list[list[float]]:
    ts = list(range(0, seconds + 1, step))
    t = d["time_to_find"].where(d["found"].astype(bool))
    return [[s, round(float((t <= s).mean()), 4)] for s in ts]


def summarize(df: pd.DataFrame, seconds: int) -> dict:
    ran = df[df["arm"].isin(ARMS)]
    arms = [a for a in ARMS if a in set(ran["arm"])]
    out = {"bugs": int(ran["vuln_id"].nunique()), "arms": []}
    per_bug = ran.groupby(["vuln_id", "arm"])["found"].mean().unstack()
    for a in arms:
        d = ran[ran["arm"] == a]
        k, n = int(d["found"].sum()), len(d)
        lo, hi = wilson(k, n)
        cmp = None
        if a != "none" and "none" in per_bug:
            both = per_bug[[a, "none"]].dropna()
            diffs = (both[a] - both["none"]).tolist()
            cmp = {"better": int(sum(x > 0 for x in diffs)), "worse": int(sum(x < 0 for x in diffs)),
                   "same": int(sum(x == 0 for x in diffs)), "p": round(sign_test(diffs), 4)}
        out["arms"].append({"arm": a, "label": ARMS[a], "found": k, "runs": n, "rate": round(k / n, 4) if n else 0,
                            "ci": [round(lo, 4), round(hi, 4)],
                            "bugs_found": int(d.loc[d["found"].astype(bool), "vuln_id"].nunique()),
                            "race": race(d, seconds), "vs_blind": cmp})
    grid = []
    for v, g in ran.groupby("vuln_id", sort=False):
        g0 = g.iloc[0]
        cells = {}
        for a in arms:
            ga = g[g["arm"] == a]
            if len(ga):
                ft = ga.loc[ga["found"].astype(bool), "time_to_find"]
                cells[a] = {"found": int(ga["found"].sum()), "of": len(ga),
                            "fastest": round(float(ft.min()), 1) if len(ft) else None}
        rank = g0.get("bug_rank_in_forecast")
        grid.append({"bug": v, "date": str(g0["fix_date"]), "kind": str(g0["crash"]),
                     "where": str(g0["frames"]).split(" <- ")[0],
                     "rank": int(rank) if pd.notna(rank) else None,
                     "of": int(g0["forecast_size"]) if pd.notna(g0.get("forecast_size")) else None, "cells": cells})
    out["grid"] = grid
    loops = ran[(ran["arm"] == "loop") & ran.get("loop_trace", pd.Series(dtype=object)).notna()] \
        if "loop_trace" in ran else ran.iloc[0:0]
    out["loop_traces"] = [{"bug": r.vuln_id, "trial": int(r.trial), "found": bool(r.found),
                           "bug_frames": str(r.frames).split(" <- "), "trace": json.loads(r.loop_trace)}
                          for r in loops.itertuples()][:40]
    skipped = df[df["arm"] == "skipped"]
    out["skipped"] = int(skipped["vuln_id"].nunique()) if len(skipped) else 0
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--glob", default="results/fuzz/rediscovery/*_ci.csv")
    ap.add_argument("--seconds", type=int, default=600)
    ap.add_argument("--out", type=Path, default=Path("app/data/experiment_lab.json"))
    a = ap.parse_args()
    projects, frames = [], []
    for f in sorted(glob.glob(a.glob)):
        df = pd.read_csv(f)
        if "arm" not in df or df.empty:
            continue
        name = Path(f).stem.removesuffix("_ci")
        projects.append({"project": name, **summarize(df, a.seconds)})
        frames.append(df.assign(vuln_id=name + ":" + df["vuln_id"].astype(str)))
    pooled = summarize(pd.concat(frames, ignore_index=True), a.seconds) if frames else None
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps({"seconds": a.seconds, "arms": ARMS, "pooled": pooled, "projects": projects},
                                separators=(",", ":"), default=lambda x: None if isinstance(x, float) and np.isnan(x) else x))
    print(a.out, len(projects), "projects")


if __name__ == "__main__":
    main()
