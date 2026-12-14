"""Score every sealed forecast whose window has closed, and rebuild the scoreboard.

A forecast is scored only after its 90-day window plus a grace period has
passed, because OSV publishes many fixes weeks after they land. Before scoring,
each forecast's files are checked against the hashes in its manifest.

Usage: python scripts/score_forecasts.py [--out forecasts] [--today 2027-04-30]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from harbinger.forecast.metrics import score  # noqa: E402
from harbinger.pipeline import load_config, load_fix_table, load_projects  # noqa: E402
from harbinger.seal import verify_hashes  # noqa: E402

MODELS = {"p_model": "Harbinger", "p_fixhist": "Past fix count", "p_churn": "Recent churn"}


def label(forecast: pd.DataFrame, fixes_by_project: dict[str, pd.DataFrame],
          start: pd.Timestamp, end: pd.Timestamp) -> pd.DataFrame:
    hits = set()
    for name, fx in fixes_by_project.items():
        window = fx[(fx["fix_ts"] >= start) & (fx["fix_ts"] < end)]
        hits |= {(name, f) for f in window["file"]}
    keys = list(zip(forecast["project"], forecast["file"]))
    return forecast.assign(label=[int(k in hits) for k in keys])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/projects.yaml")
    ap.add_argument("--cache", default=".cache")
    ap.add_argument("--out", default="forecasts")
    ap.add_argument("--today", default=None)
    args = ap.parse_args()

    cfg = load_config(args.config)
    grace = pd.Timedelta(days=cfg.get("scoring_grace_days", 30))
    today = pd.Timestamp(args.today or pd.Timestamp.now(tz="UTC").date(), tz="UTC")
    root = Path(args.out)
    root.mkdir(parents=True, exist_ok=True)
    folders = sorted(p for p in root.glob("*") if (p / "manifest.json").exists())

    due = []
    for folder in folders:
        meta = json.loads((folder / "manifest.json").read_text())
        end = pd.Timestamp(meta["window_end"], tz="UTC")
        if end + grace <= today:
            due.append((folder, meta, end))

    if due:
        fix_table, _ = load_fix_table(cfg, Path(args.cache), refresh=True)
        projects = load_projects(cfg, fix_table, Path(args.cache))
        fixes = {p.name: p.fixes for p in projects}
        for folder, meta, end in due:
            intact = verify_hashes(folder)
            if not all(intact.values()):
                sys.exit(f"{folder}: files changed after sealing: {intact}")
            fc = pd.read_csv(folder / "forecast.csv")
            scored = label(fc, fixes, pd.Timestamp(meta["forecast_date"], tz="UTC"), end)
            result = {MODELS[c]: score(scored, c) for c in MODELS}
            (folder / "score.json").write_text(json.dumps(result, indent=2) + "\n")

    rows = []
    for folder in folders:
        meta = json.loads((folder / "manifest.json").read_text())
        row = {"Forecast": meta["forecast_date"], "Window ends": meta["window_end"]}
        if (folder / "score.json").exists():
            s = json.loads((folder / "score.json").read_text())
            row["Files fixed"] = s["Harbinger"]["positives"]
            for name in MODELS.values():
                row[f"{name} top-1%"] = f"{s[name]['recall_top1pct']:.1%}"
        else:
            row["Files fixed"] = "pending"
        rows.append(row)
    board = pd.DataFrame(rows).iloc[::-1] if rows else pd.DataFrame()
    text = ["# Forecast scoreboard", "",
            "Every sealed weekly forecast, newest first. Top-1% = share of files that received a "
            "security fix which the forecast ranked in its project's top 1%.", ""]
    text.append(board.to_markdown(index=False) if not board.empty else "No forecasts yet.")
    (root / "SCOREBOARD.md").write_text("\n".join(text) + "\n")
    print(f"Scored {len(due)} forecast(s); {len(folders)} on the board.")


if __name__ == "__main__":
    main()
