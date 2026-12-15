"""The wrong-answer problem: does the definition of 'where the bug is' change which model wins?

Scores the same walk-forward forecasts (scripts/run_crash_backtest.py --save-preds) against
four ground truths for 'a security failure lands in this function in the next 90 days':

  patch   the function was changed by an OSV fix commit (what most vulnerability-prediction
          work trains and scores on)
  crash   the function is in the top-3 sanitizer crash frames of an OSS-Fuzz bug fixed then
  either  patch or crash
  both    patch and crash (the fix touched a crash frame)

For each definition: top-1% and top-5% recall of every model, its rank, and paired bootstrap
CIs (clustered by project and cutoff) for the head-to-heads whose winner flips between
definitions. Writes results/labels/label_study.md and .csv.

  python scripts/label_study.py --preds .cache/crash_preds.pkl
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from harbinger.forecast.metrics import bootstrap_recall_diff, recall_at_effort, recall_at_top  # noqa: E402

MODELS = {"p_crash_model": "Trained on crash sites", "p_patch_model": "Trained on patch sites",
          "p_histsize": "Baseline: fix history, then size", "p_fnhist": "Baseline: fix history",
          "p_size": "Baseline: size"}


def definitions(p: pd.DataFrame) -> dict[str, np.ndarray]:
    c, f = p["label"].to_numpy().astype(bool), p["patch_label"].to_numpy().astype(bool)
    return {"patch": f, "crash": c, "either": c | f, "both": c & f}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--preds", type=Path, default=Path(".cache/crash_preds.pkl"))
    ap.add_argument("--out", type=Path, default=Path("results/labels"))
    ap.add_argument("--boot", type=int, default=1000)
    a = ap.parse_args()
    p = pd.read_pickle(a.preds)
    p["p_line_crash"] = p["p_crash_model"] / np.maximum(p["loc"], 1)
    rows, defs = [], definitions(p)
    for name, y in defs.items():
        q = p.assign(label=y.astype(int))
        for col, label in MODELS.items():
            rows.append({"definition": name, "model": label, "positives": int(y.sum()),
                         "top1": recall_at_top(q, col, 0.01), "top5": recall_at_top(q, col, 0.05),
                         "lines20": recall_at_effort(q, col, 0.20)})
    t = pd.DataFrame(rows)
    for k in ("top1", "top5", "lines20"):
        t[f"rank_{k}"] = t.groupby("definition")[k].rank(ascending=False, method="min").astype(int)
    t.to_csv(a.out / "label_study.csv", index=False)

    # head-to-heads: crash model vs patch model, patch model vs best baseline, under each definition
    pairs = [("p_crash_model", "p_patch_model"), ("p_patch_model", "p_histsize"), ("p_crash_model", "p_histsize")]
    ci = []
    for name, y in defs.items():
        q = p.assign(label=y.astype(int))
        for x, z in pairs:
            for frac in (0.01, 0.05):
                r = bootstrap_recall_diff(q, x, z, frac)
                ci.append({"definition": name, "comparison": f"{MODELS[x]} vs {MODELS[z]}", "budget": f"top {frac:.0%}",
                           "diff": r["diff"], "low": r["ci_low"], "high": r["ci_high"]})
    ci = pd.DataFrame(ci)
    ci["verdict"] = np.where(ci.low > 0, "first wins", np.where(ci.high < 0, "second wins", "tie"))
    ci.to_csv(a.out / "label_study_ci.csv", index=False)

    overlap = {k: int(v.sum()) for k, v in defs.items()}
    pd.Series(overlap).to_csv(a.out / "label_study_overlap.csv", header=["positives"])
    lines = ["# The wrong-answer problem: label definitions change the leaderboard", "",
             f"Same {len(p):,} walk-forward function-forecasts (24 projects, quarterly 2022-2026), scored against four "
             "definitions of where the next security failure lands within 90 days. Positives: "
             + ", ".join(f"{k} {v:,}" for k, v in overlap.items()) + f". Only {overlap['both']:,} of "
             f"{overlap['either']:,} positive function-quarters ({overlap['both'] / max(overlap['either'], 1):.0%}) "
             "are both a patch site and a crash site.", "",
             "## Recall by definition (rank in brackets)", ""]
    for k, lab in (("top1", "top 1% of functions"), ("top5", "top 5% of functions"), ("lines20", "20% of lines")):
        piv = t.pivot(index="model", columns="definition", values=k)[list(defs)]
        rk = t.pivot(index="model", columns="definition", values=f"rank_{k}")[list(defs)]
        cell = piv.map(lambda v: f"{v:.1%}") + " (" + rk.astype(str) + ")"
        lines += [f"### Recall in the {lab}", "", cell.to_markdown(), ""]
    lines += ["## Head-to-heads with 95% bootstrap CIs", "",
              ci.assign(diff=ci["diff"].map("{:+.3f}".format),
                        CI=[f"[{l:+.3f}, {h:+.3f}]" for l, h in zip(ci.low, ci.high)])
              [["definition", "comparison", "budget", "diff", "CI", "verdict"]].to_markdown(index=False), ""]
    leaders = t.loc[t.groupby("definition").top1.idxmax()].set_index("definition").model
    lines += ["## Who leads, and which conclusions change", "",
              "Top-1% leader by definition: " + "; ".join(f"{d}: {leaders[d]}" for d in defs) + ".", ""]
    changed = ci.groupby(["comparison", "budget"]).verdict.agg(lambda v: len(set(v)) > 1)
    for (c, b) in changed[changed].index:
        parts = ci[(ci.comparison == c) & (ci.budget == b)][["definition", "verdict", "diff"]]
        lines.append(f"- {c} ({b}): " + ", ".join(f"{d} {v} ({x:+.1%})" for d, v, x in parts.itertuples(index=False)))
    rev = ci.groupby(["comparison", "budget"]).verdict.agg(lambda v: "first wins" in set(v) and "second wins" in set(v))
    lines += ["", f"Outright reversals (each side significant under some definition): {int(rev.sum())}.", ""]
    (a.out / "label_study.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
