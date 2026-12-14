"""Make, seal and save this week's forecast of where security fixes will land.

Usage: python scripts/make_forecast.py [--date 2026-12-21] [--out forecasts]

Writes forecasts/<date>/:
  forecast.csv    every file in every project, with model and baseline probabilities
  top10.md        the ten riskiest files per project, for humans
  manifest.json   hashes of the above, code commit, and data versions
  manifest.json.ots  OpenTimestamps proof (when the timestamp service is reachable)
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from harbinger.forecast.backtest import fit_predict  # noqa: E402
from harbinger.pipeline import (  # noqa: E402
    features_for, load_config, load_fix_table, load_projects, quarterly_cutoffs, sha256_file,
)
from harbinger.seal import timestamp, write_manifest  # noqa: E402


def code_commit() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True,
                              check=True).stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return "unknown"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/projects.yaml")
    ap.add_argument("--cache", default=".cache")
    ap.add_argument("--out", default="forecasts")
    ap.add_argument("--date", default=None, help="forecast date (UTC); default today")
    ap.add_argument("--no-timestamp", action="store_true")
    args = ap.parse_args()

    cfg = load_config(args.config)
    cache = Path(args.cache)
    horizon = cfg["horizon_days"]
    when = pd.Timestamp(args.date or pd.Timestamp.now(tz="UTC").date(), tz="UTC")
    folder = Path(args.out) / when.date().isoformat()
    if (folder / "manifest.json").exists():
        sys.exit(f"{folder} is already sealed; refusing to overwrite it.")

    fix_table, osv_zip = load_fix_table(cfg, cache, refresh=True)
    projects = load_projects(cfg, fix_table, cache)

    # Train on every quarterly cutoff whose 90-day outcome is already known.
    train_cutoffs = [c for c in quarterly_cutoffs(cfg["cutoff_start"], when, cfg["cutoff_step_months"])
                     if c + pd.Timedelta(days=horizon) <= when]
    train = features_for(projects, train_cutoffs, horizon)
    now = features_for(projects, [when], horizon)
    preds = fit_predict(train, now)

    preds["rank_in_project"] = preds.groupby("project")["p_model"].rank(ascending=False, method="first").astype(int)
    out = (preds[["project", "file", "p_model", "p_fixhist", "p_churn", "rank_in_project"]]
           .sort_values(["project", "rank_in_project"]))
    folder.mkdir(parents=True, exist_ok=True)
    out.to_csv(folder / "forecast.csv", index=False, float_format="%.6g")

    window_end = (when + pd.Timedelta(days=horizon)).date()
    lines = [f"# Forecast for {when.date()} to {window_end}", "",
             "Ten files per project most likely to receive a security fix in the window.", ""]
    for name, g in out.groupby("project"):
        lines += [f"## {name}", "", "| Rank | File | Probability |", "| --- | --- | --- |"]
        lines += [f"| {r.rank_in_project} | `{r.file}` | {r.p_model:.1%} |" for r in g.head(10).itertuples()]
        lines.append("")
    (folder / "top10.md").write_text("\n".join(lines))

    meta = {
        "forecast_date": when.date(), "window_end": window_end, "horizon_days": horizon,
        "code_commit": code_commit(), "osv_export_sha256": sha256_file(osv_zip),
        "train_cutoffs": [c.date() for c in train_cutoffs],
        "projects": {p.name: p.head for p in projects},
        "files_forecast": len(out),
    }
    manifest = write_manifest(folder, meta, ["forecast.csv", "top10.md"])
    status = "skipped" if args.no_timestamp else timestamp(manifest)
    (folder / "TIMESTAMP_STATUS").write_text(status + "\n")
    print(f"Sealed {len(out):,} file forecasts in {folder} (timestamp: {status})")


if __name__ == "__main__":
    main()
