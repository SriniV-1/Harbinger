import numpy as np
import pandas as pd

from harbinger.forecast.metrics import bootstrap_recall_diff, recall_at_effort, recall_at_top


def _df():
    # A 900-line function with no fix, and ten 10-line functions, one of them fixed.
    return pd.DataFrame({
        "project": "p", "cutoff": pd.Timestamp("2024-01-01"),
        "loc": [900] + [10] * 10,
        "label": [0, 1] + [0] * 9,
        "big_first": [1.0] + list(np.linspace(0.5, 0.1, 10)),
        "small_first": [0.0] + list(np.linspace(0.5, 0.1, 10)),
    })


def test_effort_penalizes_big_functions():
    d = _df()
    # Top-k sees the two rankings as equally good at the top 2 rows...
    assert recall_at_top(d, "big_first", 0.2) == recall_at_top(d, "small_first", 0.2) == 1.0
    # ...but with a 10% line budget (100 of 1000 lines), big-first spends it all
    # on the 900-line function (the first row is always read) and finds nothing.
    assert recall_at_effort(d, "big_first", 0.10) == 0.0
    assert recall_at_effort(d, "small_first", 0.10) == 1.0


def test_effort_budget_is_monotone_and_complete():
    d = _df()
    vals = [recall_at_effort(d, "big_first", f) for f in (0.01, 0.5, 0.91, 1.0)]
    assert vals == sorted(vals) and vals[-1] == 1.0


def test_bootstrap_effort():
    r = bootstrap_recall_diff(_df(), "small_first", "big_first", 0.10, n=50, effort_col="loc")
    assert r["diff"] == 1.0 and r["p_a_better"] == 1.0
