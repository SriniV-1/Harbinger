"""Sealing must detect any change to a forecast after it was written."""

import json

import pandas as pd

from harbinger.seal import verify_hashes, write_manifest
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


def test_recall_ranks_within_each_forecast():
    import pandas as pd
    from harbinger.forecast.metrics import recall_at_top
    # Cutoff 1 has uniformly high scores, cutoff 2 low; the positive in cutoff 2
    # is its top file and must count as a hit even though cutoff 1 outranks it.
    df = pd.DataFrame({
        "project": ["a"] * 200,
        "cutoff": [1] * 100 + [2] * 100,
        "p": [0.9] * 100 + [0.1] * 99 + [0.2],
        "label": [0] * 199 + [1],
    })
    assert recall_at_top(df, "p", 0.01) == 1.0


def test_bootstrap_diff_detects_clear_winner():
    import numpy as np
    import pandas as pd
    from harbinger.forecast.metrics import bootstrap_recall_diff
    rng = np.random.default_rng(0)
    rows = []
    for g in range(40):
        lab = np.zeros(100, dtype=int)
        lab[:2] = 1
        good = lab + rng.random(100) * 0.5   # positives always on top
        bad = rng.random(100)
        rows.append(pd.DataFrame({"project": "p", "cutoff": g, "label": lab, "good": good, "bad": bad}))
    df = pd.concat(rows)
    r = bootstrap_recall_diff(df, "good", "bad", frac=0.02, n=500)
    assert r["diff"] > 0.8 and r["ci_low"] > 0.5 and r["p_a_better"] == 1.0


def test_ties_are_not_broken_by_row_order():
    import pandas as pd
    from harbinger.forecast.metrics import recall_at_top
    # 1,000 tied rows; the only positive is first in row order.
    df = pd.DataFrame({"project": "p", "label": [1] + [0] * 999, "s": 0.0})
    hits = [recall_at_top(df.iloc[:n], "s", 0.01) for n in range(900, 1000, 7)]
    assert sum(hits) < len(hits)  # row 0 is not always picked
