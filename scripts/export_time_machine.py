"""Export walk-forward forecasts for the app's Time Machine view.

For each forecast date and project: how many functions were scored, the top 25 by each
ranking (forecast and baselines), and every function that actually failed in the next
90 days (crash site and/or patch site) with its rank under each ranking. Only scores made
at that date are exported, so the view shows exactly what was knowable then.

  python scripts/export_time_machine.py --preds .cache/crash_preds.pkl --out app/data/time_machine.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from harbinger.forecast.metrics import TIEBREAK_SEED  # noqa: E402

RANKINGS = {"harbinger": "p_crash_model", "history_size": "p_histsize", "size": "p_size"}
TOP = 25


def rank_within(g: pd.DataFrame, col: str) -> np.ndarray:
    """1 = riskiest; ties broken exactly as the backtest metrics break them, so the
    app's top-1% counts match the published recall numbers."""
    u = np.random.default_rng(TIEBREAK_SEED + len(g)).random(len(g))
    order = np.lexsort((u, -g[col].to_numpy()))
    r = np.empty(len(g), dtype=int)
    r[order] = np.arange(1, len(g) + 1)
    return r


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--preds", type=Path, default=Path(".cache/crash_preds.pkl"))
    ap.add_argument("--out", type=Path, default=Path("app/data/time_machine.json"))
    a = ap.parse_args()
    p = pd.read_pickle(a.preds)
    p["random"] = 0.0
    dates = []
    for t, gd in p.groupby("cutoff"):
        projects = []
        for proj, g in gd.groupby("project"):
            g = g.reset_index(drop=True)
            ranks = {k: rank_within(g, c) for k, c in RANKINGS.items()}
            ranks["random"] = rank_within(g, "random")
            fail = (g["label"] == 1) | (g["patch_label"] == 1)
            failures = [{"name": n, "path": pa, "crash": bool(c), "patch": bool(f),
                         "rank": {k: int(r[i]) for k, r in ranks.items()}}
                        for i, (n, pa, c, f) in enumerate(zip(g.name, g.path, g.label, g.patch_label)) if fail.iloc[i]]
            top = {k: [{"name": g.name[i], "path": g.path[i], "p": round(float(g[RANKINGS.get(k, "random")][i]), 5),
                        "failed": bool(fail.iloc[i])}
                       for i in np.argsort(r)[:TOP]] for k, r in ranks.items() if k != "random"}
            projects.append({"project": proj, "functions": len(g), "failures": failures, "top": top})
        dates.append({"date": str(pd.Timestamp(t).date()), "projects": projects})
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps({"horizon_days": 90, "top": TOP, "rankings": list(RANKINGS) + ["random"],
                                 "dates": dates}, separators=(",", ":")))
    print(a.out, f"{a.out.stat().st_size / 1e6:.1f} MB", len(dates), "dates")


if __name__ == "__main__":
    main()
