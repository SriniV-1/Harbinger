"""Run the CVE-location walk-forward backtest end to end.

Usage: python scripts/run_backtest.py [--config configs/projects.yaml] [--cache .cache] [--out results]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from harbinger.forecast.backtest import feature_importance, walk_forward  # noqa: E402
from harbinger.forecast.metrics import calibration_table, score  # noqa: E402
from harbinger.forecast.report import calibration_plot, per_project  # noqa: E402
from harbinger.pipeline import (  # noqa: E402
    features_for, load_config, load_fix_table, load_projects, quarterly_cutoffs,
)

MODELS = {"p_model": "Harbinger model", "p_rank": "Experimental: LambdaRank + isotonic", "p_fixhist": "Baseline: past fix count", "p_churn": "Baseline: recent churn"}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/projects.yaml")
    ap.add_argument("--cache", default=".cache")
    ap.add_argument("--out", default="results")
    ap.add_argument("--report-only", action="store_true",
                    help="rebuild the report from results/predictions.csv.gz without refitting")
    args = ap.parse_args()
    cfg = load_config(args.config)
    cache, out = Path(args.cache), Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    horizon = cfg["horizon_days"]

    if args.report_only:
        dataset = pd.read_csv(out / "dataset.csv.gz", parse_dates=["cutoff"])
        coverage = pd.read_csv(out / "coverage.csv")
        preds = pd.read_csv(out / "predictions.csv.gz", parse_dates=["cutoff"])
    else:
        fix_table, _ = load_fix_table(cfg, cache)
        projects = load_projects(cfg, fix_table, cache)
        cutoffs = quarterly_cutoffs(cfg["cutoff_start"], cfg["cutoff_end"], cfg["cutoff_step_months"])
        dataset = features_for(projects, cutoffs, horizon)
        coverage = pd.DataFrame([
            {"project": p.name, "osv_fixes": p.osv_fixes, "fixes_on_main_branch": p.matched_fixes,
             "commits": p.log["sha"].nunique()} for p in projects])
        coverage.to_csv(out / "coverage.csv", index=False)
        dataset.to_csv(out / "dataset.csv.gz", index=False)
        preds = walk_forward(dataset, horizon_days=horizon, with_ranker=True)
        preds.to_csv(out / "predictions.csv.gz", index=False)

    overall = pd.DataFrame({MODELS[c]: score(preds, c) for c in MODELS}).T
    per_cutoff = []
    for t, g in preds.groupby("cutoff"):
        row = {"cutoff": t.date()}
        for c in MODELS:
            s = score(g, c)
            row[f"{c}_brier"], row[f"{c}_r1"] = s["brier"], s["recall_top1pct"]
        row["positives"] = int(g["label"].sum())
        per_cutoff.append(row)
    per_cutoff = pd.DataFrame(per_cutoff)
    per_cutoff.to_csv(out / "per_cutoff.csv", index=False)
    calib = calibration_table(preds, "p_model")
    calib.to_csv(out / "calibration.csv")
    importance = feature_importance(dataset)
    plot_note = calibration_plot(preds, {"p_model": MODELS["p_model"], "p_fixhist": MODELS["p_fixhist"]},
                                 out / "calibration.png")
    proj = per_project(preds, ["p_model", "p_fixhist", "p_churn"])
    proj.to_csv(out / "per_project.csv", index=False)

    wins_brier = int((per_cutoff["p_model_brier"] < per_cutoff[["p_fixhist_brier", "p_churn_brier"]].min(axis=1)).sum())
    wins_r1 = int((per_cutoff["p_model_r1"] > per_cutoff[["p_fixhist_r1", "p_churn_r1"]].max(axis=1)).sum())
    n = len(per_cutoff)
    lines = [
        "# Backtest: where will the next security fix land?",
        "",
        f"Projects: {coverage['project'].nunique()} · evaluation cutoffs: {n} "
        f"({per_cutoff['cutoff'].min()} to {per_cutoff['cutoff'].max()}) · horizon: {horizon} days · "
        f"file-forecasts scored: {len(preds):,} · files that got a security fix: {int(preds['label'].sum()):,}",
        "",
        "## Overall",
        "",
        overall.to_markdown(floatfmt=".4f"),
        "",
        f"Harbinger had the best Brier score on {wins_brier}/{n} cutoffs and the best top-1% recall on {wins_r1}/{n}.",
        "",
        "Labels are OSS-Fuzz security bugs (mostly memory-safety) with a fix commit on the default branch. "
        "The feature set was chosen after comparing a small number of variants on these same cutoffs, "
        "so treat these numbers as optimistic; the sealed weekly forecasts are the unbiased test.",
        "",
        "## Calibration (Harbinger model, deciles)",
        "",
        calib.to_markdown(floatfmt=".4f"),
        "",
        plot_note,
        "",
        "## Per project (top-5% recall within each forecast)",
        "",
        "Positives = files that got a security fix in the 90-day window, summed over cutoffs.",
        "",
        proj.to_markdown(index=False, floatfmt=".3f"),
        "",
        "## Most important features",
        "",
        (importance / importance.sum()).head(10).rename("share of gain").to_frame().to_markdown(floatfmt=".3f"),
        "",
        "## Data coverage",
        "",
        coverage.to_markdown(index=False),
    ]
    (out / "backtest_summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
