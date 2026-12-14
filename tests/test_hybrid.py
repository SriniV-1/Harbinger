import pandas as pd

from harbinger.forecast.hybrid import has_history, hybrid_score
from harbinger.forecast.metrics import recall_at_top


def _df():
    return pd.DataFrame({
        "project": "p", "cutoff": pd.Timestamp("2024-01-01"),
        "p_fnhist": [0.01, 0.01, 0.01, 0.30, 0.01],
        "p_model":  [0.90, 0.10, 0.20, 0.05, 0.50],
        "loc":      [500, 10, 10, 50, 10],
        "label":    [0, 0, 0, 1, 1],
    })


def test_history_tier_goes_first():
    d = _df()
    assert has_history(d).tolist() == [False, False, False, True, False]
    s = hybrid_score(d)
    assert s.idxmax() == 3                      # the previously fixed function leads
    assert s.iloc[0] > s.iloc[4] > s.iloc[2]    # model orders the rest
    assert recall_at_top(d.assign(h=s), "h", 0.2) == 0.5


def test_per_line_orders_the_rest_by_density():
    d = _df()
    s = hybrid_score(d, per_line=True)
    assert s.idxmax() == 3
    assert s.iloc[4] > s.iloc[0]                # 0.5/10 beats 0.9/500
