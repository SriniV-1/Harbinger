import json

import pandas as pd

from scripts.export_experiment_lab import sign_test, summarize, wilson


def _df():
    rows = []
    for bug, finds in [("B1", {"none": [0, 0, 0], "loop": [1, 1, 0]}), ("B2", {"none": [1, 0, 0], "loop": [1, 1, 1]}),
                       ("B3", {"none": [0, 0, 0], "loop": [0, 0, 0]})]:
        for arm, fs in finds.items():
            for t, f in enumerate(fs):
                rows.append({"vuln_id": bug, "arm": arm, "trial": t, "found": bool(f), "time_to_find": 100.0 * (t + 1) if f else None,
                             "fix_date": "2022-01-01", "crash": "Heap-buffer-overflow", "frames": "f <- g",
                             "bug_rank_in_forecast": 5, "forecast_size": 100})
    return pd.DataFrame(rows)


def test_summary_counts_and_race():
    s = summarize(_df(), 600)
    arms = {a["arm"]: a for a in s["arms"]}
    assert arms["loop"]["found"] == 5 and arms["none"]["found"] == 1
    assert arms["loop"]["vs_blind"] == {"better": 2, "worse": 0, "same": 1, "p": 0.5}
    race = dict(map(tuple, arms["loop"]["race"]))
    assert race[0] == 0 and race[600] == round(5 / 9, 4) and race[150] == round(2 / 9, 4)
    json.dumps(s)  # serialisable
    assert s["grid"][0]["cells"]["loop"] == {"found": 2, "of": 3, "fastest": 100.0}


def test_stats_helpers():
    lo, hi = wilson(5, 10)
    assert 0.2 < lo < 0.5 < hi < 0.8
    assert sign_test([1, 1, 1, 1, 1]) == 0.0625
    assert sign_test([0, 0]) == 1.0
