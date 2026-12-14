import pandas as pd

from scripts.run_crash_backtest import crash_labels


def test_crash_labels_window_and_generic_names():
    t0, t1 = pd.Timestamp("2024-01-01", tz="UTC"), pd.Timestamp("2024-04-01", tz="UTC")
    d = pd.DataFrame({"cutoff": [t0] * 8 + [t1],
                      "name": ["read_bits", "Lookup::apply", "a::apply", "b::apply", "c::apply", "d::apply",
                               "e::apply", "other", "read_bits"]})
    ev = pd.DataFrame({"fix_ts": [pd.Timestamp("2024-02-01", tz="UTC")] * 2, "frame": ["read_bits", "apply"],
                       "vuln_id": ["V", "V"]})
    y = crash_labels(d, ev, 90)
    assert y.tolist() == [1, 0, 0, 0, 0, 0, 0, 0, 0]   # 'apply' is generic (6 matches); t1 window has no fix
