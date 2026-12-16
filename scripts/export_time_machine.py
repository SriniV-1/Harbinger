"""Export walk-forward forecasts for the app's Time Machine view.

For each forecast date and project: how many functions were scored, the top 25 by each
ranking (forecast and baselines), and every function that actually failed in the next
90 days (crash site and/or patch site) with its rank under each ranking. Only scores made
at that date are exported, so the view shows exactly what was knowable then.

  python scripts/export_time_machine.py --preds .cache/crash_preds_why.pkl --out app/data/time_machine.json

With --detail-dir, also writes one file per project for the drill-down: every function that was
in Harbinger's top 25 or failed on some date, with its rank on every forecast date (its risk
trajectory), what happened after each date, and the model's top reasons (TreeSHAP, from the
`why` column that `run_crash_backtest.py --explain-top` saves).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from harbinger.forecast.explain import reasons  # noqa: E402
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
    ap.add_argument("--detail-dir", type=Path, default=None)
    a = ap.parse_args()
    p = pd.read_pickle(a.preds)
    p["random"] = 0.0
    dates = []
    detail_rows = []
    date_index = {t: i for i, t in enumerate(sorted(p.cutoff.unique()))}
    for t, gd in p.groupby("cutoff"):
        projects = []
        for proj, g in gd.groupby("project"):
            g = g.reset_index(drop=True)
            ranks = {k: rank_within(g, c) for k, c in RANKINGS.items()}
            ranks["random"] = rank_within(g, "random")
            if a.detail_dir:
                detail_rows.append(pd.DataFrame({
                    "project": proj, "di": date_index[t], "n": len(g), "path": g.path, "name": g.name,
                    "rank": ranks["harbinger"], "p": g.p_crash_model.round(5), "crash": g.label.astype(bool),
                    "patch": g.patch_label.astype(bool), "why": g["why"] if "why" in g else None}))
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
    if a.detail_dir:
        write_details(pd.concat(detail_rows, ignore_index=True), [d["date"] for d in dates], a.detail_dir)


def project_slug(project: str) -> str:
    return project.replace("/", "__")


def write_details(d: pd.DataFrame, dates: list[str], out: Path) -> None:
    """Per project: functions ever in the top 25 or ever failing, with their trajectory and reasons."""
    out.mkdir(parents=True, exist_ok=True)
    d["key"] = d.path + "::" + d.name
    for proj, g in d.groupby("project"):
        keep = set(g.loc[(g["rank"] <= TOP) | g.crash | g.patch, "key"])
        g = g[g.key.isin(keep)].sort_values(["key", "di"])
        funcs = {}
        for key, f in g.groupby("key", sort=False):
            funcs[key] = {
                "name": f.name.iloc[0], "path": f.path.iloc[0],
                "traj": [[int(r.di), int(r.rank), int(r.n), float(r.p)] for r in f.itertuples()],
                "events": [[int(r.di), "both" if r.crash and r.patch else "crash" if r.crash else "patch"]
                           for r in f.itertuples() if r.crash or r.patch],
                "why": {str(int(r.di)): reasons(r.why) for r in f.itertuples() if isinstance(r.why, list)},
            }
        (out / f"{project_slug(proj)}.json").write_text(
            json.dumps({"project": proj, "dates": dates, "top": TOP, "functions": funcs}, separators=(",", ":")))
    print(out, len(list(out.glob("*.json"))), "project detail files")


if __name__ == "__main__":
    main()
