import pandas as pd

from harbinger.pipeline import evaluated, forecast_only_cutoffs


def test_forecast_only_quarters_are_after_cutoff_end():
    cfg = {"cutoff_end": "2026-07-01", "forecast_until": "2026-12-31", "cutoff_step_months": 3}
    assert forecast_only_cutoffs(cfg) == [pd.Timestamp("2026-10-01", tz="UTC")]
    assert forecast_only_cutoffs({"cutoff_end": "2026-07-01"}) == []


def test_open_quarters_are_never_scored():
    p = pd.DataFrame({"cutoff": pd.to_datetime(["2026-04-01", "2026-07-01", "2026-10-01"], utc=True), "x": [1, 2, 3]})
    assert evaluated(p, {"cutoff_end": "2026-07-01"}).x.tolist() == [1, 2]
