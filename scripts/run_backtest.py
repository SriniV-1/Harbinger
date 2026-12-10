"""Run the CVE-location walk-forward backtest end to end.

Usage: python scripts/run_backtest.py [--config configs/projects.yaml] [--cache .cache] [--out results]
"""

from __future__ import annotations

import argparse
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from foresight.data.git_history import clone_or_update, commit_log, files_at, is_source_file  # noqa: E402
from foresight.data.osv import download_ecosystem, load_fixes, normalize_repo  # noqa: E402
from foresight.forecast.backtest import feature_importance, walk_forward  # noqa: E402
from foresight.forecast.features import build_features  # noqa: E402
from foresight.forecast.metrics import calibration_table, score  # noqa: E402

MODELS = {"p_model": "Foresight model", "p_fixhist": "Baseline: past fix count", "p_churn": "Baseline: recent churn"}


def project_rows(url: str, fixes_df: pd.DataFrame, cutoffs: list[pd.Timestamp], cache: Path, horizon: int):
    repo_dir = clone_or_update(url, cache / "repos")
    log = commit_log(repo_dir)
    by_sha = log[log["file"].map(is_source_file)]
    proj_fixes = fixes_df[fixes_df["repo"] == normalize_repo(url)]
    matched = proj_fixes.merge(by_sha, left_on="commit", right_on="sha", how="inner")
    fixes = (
        matched.assign(fix_ts=matched["ts"],
                       known_ts=matched[["ts", "published"]].max(axis=1))
        .groupby(["sha", "file"], as_index=False)
        .agg(fix_ts=("fix_ts", "min"), known_ts=("known_ts", "min"))
    )
    stats = {
        "project": url.split("github.com/")[-1],
        "osv_fixes": proj_fixes["commit"].nunique(),
        "fixes_on_main_branch": matched["commit"].nunique(),
        "commits": log["sha"].nunique(),
    }
    frames = []
    for t in cutoffs:
        f = build_features(log, fixes, files_at(repo_dir, t), t, horizon)
        if not f.empty:
            frames.append(f.assign(project=stats["project"], cutoff=t))
    return (pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()), stats


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/projects.yaml")
    ap.add_argument("--cache", default=".cache")
    ap.add_argument("--out", default="results")
    args = ap.parse_args()
    cfg = yaml.safe_load(Path(args.config).read_text())
    cache, out = Path(args.cache), Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    zip_path = download_ecosystem(cfg["ecosystem"], cache / "osv")
    fixes_df = pd.DataFrame([r.__dict__ for r in load_fixes(zip_path, cfg["ecosystem"])])
    fixes_df["published"] = pd.to_datetime(fixes_df["published"], utc=True, format="ISO8601")

    cutoffs = list(pd.date_range(cfg["cutoff_start"], cfg["cutoff_end"],
                                 freq=f"{cfg['cutoff_step_months']}MS", tz="UTC"))
    horizon = cfg["horizon_days"]

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(
            lambda u: project_rows(u, fixes_df, cutoffs, cache, horizon), cfg["projects"]))
    dataset = pd.concat([r[0] for r in results if not r[0].empty], ignore_index=True)
    coverage = pd.DataFrame([r[1] for r in results])
    coverage.to_csv(out / "coverage.csv", index=False)
    dataset.to_csv(out / "dataset.csv.gz", index=False)

    preds = walk_forward(dataset, horizon_days=horizon)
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
        f"Foresight had the best Brier score on {wins_brier}/{n} cutoffs and the best top-1% recall on {wins_r1}/{n}.",
        "",
        "Labels are OSS-Fuzz security bugs (mostly memory-safety) with a fix commit on the default branch. "
        "The feature set was chosen after comparing a small number of variants on these same cutoffs, "
        "so treat these numbers as optimistic; the sealed weekly forecasts are the unbiased test.",
        "",
        "## Calibration (Foresight model, deciles)",
        "",
        calib.to_markdown(floatfmt=".4f"),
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
