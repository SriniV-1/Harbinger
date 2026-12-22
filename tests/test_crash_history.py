import numpy as np
import pandas as pd

from harbinger.forecast.crash_history import CRASH_HISTORY_COLUMNS, NEVER, crash_history_features

T0, T1 = pd.Timestamp("2024-01-01", tz="UTC"), pd.Timestamp("2024-04-01", tz="UTC")


def _ev(rows):
    df = pd.DataFrame(rows, columns=["fix_ts", "known_ts", "frame", "vuln_id"])
    df[["fix_ts", "known_ts"]] = df[["fix_ts", "known_ts"]].apply(pd.to_datetime, utc=True)
    return df


ROWS = pd.DataFrame({"cutoff": [T0, T0, T0, T1, T1],
                     "path": ["a.c", "a.c", "b.c", "a.c", "a.c"],
                     "name": ["read_bits", "helper", "ns::read_bits", "read_bits", "helper"]})
PAST = [("2023-10-01", "2023-11-01", "read_bits", "V1")]


def test_counts_past_crashes_by_short_name():
    f = crash_history_features(ROWS, _ev(PAST))
    assert f["crash_hist"].tolist() == [1, 0, 1, 1, 0]          # ns::read_bits matches by short name
    assert f.loc[0, "crash_days_since"] == 92 and f.loc[1, "crash_days_since"] == NEVER
    assert f.loc[3, "crash_decay"] < f.loc[0, "crash_decay"] < 1   # decays with age
    assert f["file_crash_fns"].tolist() == [1, 1, 1, 1, 1]
    assert list(f.columns) == CRASH_HISTORY_COLUMNS


def test_future_crashes_do_not_change_features():
    before = crash_history_features(ROWS, _ev(PAST))
    later = PAST + [("2024-02-01", "2024-02-15", "helper", "V2"),     # fixed after T0
                    ("2023-12-01", "2024-02-01", "helper", "V3")]     # fixed before T0, published after
    after = crash_history_features(ROWS, _ev(later))
    pd.testing.assert_frame_equal(before[ROWS["cutoff"] == T0], after[ROWS["cutoff"] == T0])
    # both are known by T1
    assert after.loc[4, "crash_hist"] == 2


def test_no_events():
    f = crash_history_features(ROWS, _ev([]))
    assert (f["crash_hist"] == 0).all() and (f["crash_days_since"] == NEVER).all()
    assert f.dtypes.map(lambda t: t == np.float32).all()


def test_fit_crash_model_averages_seeds_and_ranks_signal():
    import numpy as np
    import pandas as pd
    from scripts.run_crash_backtest import fit_crash_model
    rng = np.random.default_rng(0)
    x = rng.random(4000)
    train = pd.DataFrame({"f": x, "g": rng.random(4000), "label": (rng.random(4000) < x ** 8).astype(int)})
    one, five = fit_crash_model(train, ["f", "g"], n_seeds=1), fit_crash_model(train, ["f", "g"], n_seeds=5)
    rows = pd.DataFrame({"f": [0.05, 0.95], "g": [0.5, 0.5]})
    p1, p5 = one(rows), five(rows)
    assert p5[1] > p5[0] and p1[1] > p1[0]
    assert not np.allclose(p1, p5)  # the ensemble is not the single model
