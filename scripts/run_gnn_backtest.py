"""Walk-forward backtest of the call-graph GNN against the LightGBM function model.

Usage: python scripts/run_gnn_backtest.py [--retrain-every 4] [--epochs 15] [--seed 0]

Reads the cached function datasets and call graphs written by
run_function_backtest.py. The GNN is retrained every `retrain_every` cutoffs on
snapshots whose label windows closed before the retrain date, so every
prediction uses only the past. Writes results/functions/gnn_summary.md.
"""
from __future__ import annotations

import argparse
import glob
import pickle
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from harbinger.forecast.function_features import FUNCTION_FEATURES  # noqa: E402
from harbinger.forecast.metrics import bootstrap_recall_diff, score  # noqa: E402
from harbinger.models.gnn import Scaler, predict, to_graph, train  # noqa: E402


def load(cache: Path):
    snaps = []
    for f in sorted(glob.glob(str(cache / "fdata" / "*__*.pkl"))):
        d = pickle.loads(Path(f).read_bytes())
        gpath = cache / "fgraph" / Path(f).name
        if d.empty or not gpath.exists():
            continue
        graphs = pickle.loads(gpath.read_bytes())
        for t, rows in d.groupby("cutoff"):
            if t in graphs:
                snaps.append((t, rows.reset_index(drop=True), graphs[t]))
    return snaps


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default=".cache")
    ap.add_argument("--out", default="results/functions")
    ap.add_argument("--retrain-every", type=int, default=4)
    ap.add_argument("--epochs", type=int, default=15)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--horizon", type=int, default=90)
    args = ap.parse_args()
    torch.set_num_threads(4)
    cache, out = Path(args.cache), Path(args.out)
    snaps = load(cache)
    cutoffs = sorted({t for t, _, _ in snaps})
    h = pd.Timedelta(days=args.horizon)
    outs, model, scaler, trained_at = [], None, None, None
    eval_cutoffs = [t for t in cutoffs if len([c for c in cutoffs if c + h <= t]) >= 4]
    for i, t in enumerate(eval_cutoffs):
        if model is None or i % args.retrain_every == 0:
            tr = [(r, e) for c, r, e in snaps if c + h <= t]
            scaler = Scaler().fit(np.concatenate([r[FUNCTION_FEATURES].to_numpy(np.float64) for r, _ in tr]))
            data = [to_graph(r, e, FUNCTION_FEATURES, scaler) for r, e in tr]
            t0 = time.time()
            model = train(data, len(FUNCTION_FEATURES), epochs=args.epochs, seed=args.seed)
            trained_at = t
            print(f"trained at {t.date()} on {len(data)} graphs in {time.time() - t0:.0f}s", flush=True)
        for c, rows, edges in snaps:
            if c == t:
                g = to_graph(rows, edges, FUNCTION_FEATURES, scaler)
                outs.append(rows[["project", "cutoff", "path", "name", "label"]].assign(
                    p_gnn=predict(model, g), gnn_trained_at=trained_at))
    gnn = pd.concat(outs, ignore_index=True)
    gnn.to_pickle(cache / "fdata" / f"gnn_predictions_s{args.seed}.pkl")
    lgbm = pd.read_pickle(cache / "fdata" / "predictions.pkl")
    both = lgbm.merge(gnn[["project", "cutoff", "path", "name", "p_gnn"]],
                      on=["project", "cutoff", "path", "name"], how="inner")
    grp = both.groupby(["project", "cutoff"])
    both["p_ensemble"] = (grp["p_model"].rank(pct=True) + grp["p_gnn"].rank(pct=True)) / 2
    names = {"p_gnn": "Call-graph GNN", "p_model": "LightGBM function model",
             "p_ensemble": "Ensemble (rank average)", "p_fnhist": "Baseline: function fix history",
             "p_size": "Baseline: function size (LOC)"}
    overall = pd.DataFrame({names[c]: score(both, c) for c in names}).T
    overall.loc["Ensemble (rank average)", "brier"] = np.nan  # ranks are not probabilities
    ci = []
    for a, b in [("p_gnn", "p_model"), ("p_gnn", "p_fnhist"), ("p_ensemble", "p_model"),
                 ("p_ensemble", "p_fnhist"), ("p_ensemble", "p_size")]:
        for frac in (0.01, 0.05):
            r = bootstrap_recall_diff(both, a, b, frac)
            ci.append({"model": names[a], "vs": names[b], "top": f"{frac:.0%}", "recall diff": r["diff"],
                       "95% CI": f"[{r['ci_low']:+.3f}, {r['ci_high']:+.3f}]", "P(better)": r["p_a_better"]})
    lines = [
        "# Call-graph GNN vs LightGBM (function level)", "",
        f"{len(both):,} function-forecasts, {int(both['label'].sum())} fixed functions, "
        f"{both['cutoff'].nunique()} cutoffs. GNN retrained every {args.retrain_every} cutoffs, "
        f"{args.epochs} epochs, seed {args.seed}.", "",
        overall.to_markdown(floatfmt=".4f"), "",
        "## Paired comparisons (cluster bootstrap over project-quarters)", "",
        pd.DataFrame(ci).to_markdown(index=False, floatfmt="+.3f"), "",
    ]
    (out / f"gnn_summary_s{args.seed}.md").write_text("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
