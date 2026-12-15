import hashlib
import json
from pathlib import Path

from scripts.export_ledger import build

ROOT = Path(__file__).resolve().parents[1]


def test_ledger_index_matches_sealed_files():
    data = build(ROOT / "forecasts")
    assert data["entries"], "no sealed forecasts found"
    dates = [e["date"] for e in data["entries"]]
    assert dates == sorted(dates, reverse=True)
    for e in data["entries"]:
        folder = ROOT / "forecasts" / e["date"]
        man = json.loads((folder / "manifest.json").read_text())
        assert hashlib.sha256((folder / "forecast.csv").read_bytes()).hexdigest() == man["files"]["forecast.csv"]
        # The browser verifier reads the stamped digest at a fixed offset of the OTS proof.
        ots = (folder / "manifest.json.ots").read_bytes()
        assert ots[33:65].hex() == hashlib.sha256((folder / "manifest.json").read_bytes()).hexdigest()
        for rows in e["top"].values():
            assert [r["rank"] for r in rows] == list(range(1, len(rows) + 1))
