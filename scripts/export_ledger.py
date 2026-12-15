"""Write app/data/ledger.json: the index the app's Ledger view reads.

The view fetches each sealed forecast's own files from ../forecasts/<date>/ and
re-checks the hash chain in the browser, so this index holds only what is needed
to list the forecasts and show their headline predictions. Nothing here is trusted
by the verifier: hashes are recomputed from the sealed files themselves.

Usage: python scripts/export_ledger.py [--forecasts forecasts] [--out app/data/ledger.json]
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

TOP_PER_PROJECT = 5


def code_map(ledger_code: Path) -> dict[str, str]:
    """Original code_commit -> rewritten commit on main (same tree), from LEDGER_CODE.md."""
    if not ledger_code.exists():
        return {}
    rows = re.findall(r"\|\s*[\d-]+\s*\|\s*([0-9a-f]{40})\s*\|\s*([0-9a-f]{40})\s*\|", ledger_code.read_text())
    return dict(rows)


def top_predictions(forecast_csv: Path) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    with forecast_csv.open(newline="") as f:
        for row in csv.DictReader(f):
            if int(row["rank_in_project"]) <= TOP_PER_PROJECT:
                out.setdefault(row["project"], []).append(
                    {"file": row["file"], "p": round(float(row["p_model"]), 4), "rank": int(row["rank_in_project"])})
    for v in out.values():
        v.sort(key=lambda r: r["rank"])
    return out


def build(root: Path) -> dict:
    remap = code_map(root / "LEDGER_CODE.md")
    entries = []
    for folder in sorted((p for p in root.iterdir() if (p / "manifest.json").exists()), reverse=True):
        m = json.loads((folder / "manifest.json").read_text())
        score = folder / "score.json"
        entries.append({
            "date": m["forecast_date"],
            "window_end": m["window_end"],
            "horizon_days": m["horizon_days"],
            "files_forecast": m["files_forecast"],
            "projects": len(m["projects"]),
            "code_commit": m["code_commit"],
            "code_on_main": remap.get(m["code_commit"], m["code_commit"]),
            "has_proof": (folder / "manifest.json.ots").exists(),
            "score": json.loads(score.read_text()) if score.exists() else None,
            "top": top_predictions(folder / "forecast.csv"),
        })
    return {"forecasts_dir": "../forecasts", "entries": entries}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--forecasts", default="forecasts")
    ap.add_argument("--out", default="app/data/ledger.json")
    a = ap.parse_args()
    data = build(Path(a.forecasts))
    Path(a.out).write_text(json.dumps(data, separators=(",", ":")) + "\n")
    print(f"{len(data['entries'])} sealed forecasts -> {a.out}")


if __name__ == "__main__":
    main()
