"""Sealing must detect any change to a forecast after it was written."""

import json

import pandas as pd

from foresight.seal import verify_hashes, write_manifest
from scripts.score_forecasts import label


def test_manifest_detects_tampering(tmp_path):
    (tmp_path / "forecast.csv").write_text("project,file,p_model\na,x.c,0.1\n")
    write_manifest(tmp_path, {"forecast_date": "2026-12-21"}, ["forecast.csv"])
    assert verify_hashes(tmp_path) == {"forecast.csv": True}
    (tmp_path / "forecast.csv").write_text("project,file,p_model\na,x.c,0.9\n")
    assert verify_hashes(tmp_path) == {"forecast.csv": False}
    assert json.loads((tmp_path / "manifest.json").read_text())["forecast_date"] == "2026-12-21"


def test_label_uses_only_fixes_inside_window():
    fc = pd.DataFrame({"project": ["a", "a", "a"], "file": ["x.c", "y.c", "z.c"]})
    fixes = {"a": pd.DataFrame({
        "file": ["x.c", "y.c", "z.c"],
        "fix_ts": pd.to_datetime(["2026-12-20", "2027-01-15", "2027-03-21"], utc=True),
    })}
    out = label(fc, fixes, pd.Timestamp("2026-12-21", tz="UTC"), pd.Timestamp("2027-03-21", tz="UTC"))
    assert out["label"].tolist() == [0, 1, 0]
