"""Features at cutoff T must not change when anything after T is added."""

import pandas as pd

from foresight.forecast.backtest import walk_forward
from foresight.forecast.features import FEATURE_COLUMNS, build_features

T = pd.Timestamp("2024-01-01", tz="UTC")


def _log(rows):
    return pd.DataFrame(rows, columns=["sha", "ts", "author", "file"]).assign(
        ts=lambda d: pd.to_datetime(d["ts"], utc=True))


def _fixes(rows):
    return pd.DataFrame(rows, columns=["sha", "fix_ts", "known_ts", "file"]).assign(
        fix_ts=lambda d: pd.to_datetime(d["fix_ts"], utc=True),
        known_ts=lambda d: pd.to_datetime(d["known_ts"], utc=True))


BASE_LOG = [
    ("a1", "2023-03-01", "x@a", "src/parse.c"),
    ("a2", "2023-11-01", "y@a", "src/parse.c"),
    ("a3", "2023-12-01", "x@a", "src/util.c"),
]
BASE_FIXES = [("a2", "2023-11-01", "2023-12-01", "src/parse.c")]
FILES = ["src/parse.c", "src/util.c"]


def test_future_commits_do_not_change_features():
    before = build_features(_log(BASE_LOG), _fixes(BASE_FIXES), FILES, T)
    future_log = BASE_LOG + [("f1", "2024-02-01", "z@a", "src/util.c")]
    future_fixes = BASE_FIXES + [("f1", "2024-02-01", "2024-03-01", "src/util.c")]
    after = build_features(_log(future_log), _fixes(future_fixes), FILES, T)
    pd.testing.assert_frame_equal(before[FEATURE_COLUMNS], after[FEATURE_COLUMNS])
    # ...but the future fix does show up as the label.
    assert after.set_index("file").loc["src/util.c", "label"] == 1


def test_fix_published_after_cutoff_is_not_known():
    # Fix committed before T but disclosed after T: not usable as a feature.
    fixes = _fixes([("a2", "2023-11-01", "2024-02-01", "src/parse.c")])
    f = build_features(_log(BASE_LOG), fixes, FILES, T).set_index("file")
    assert f.loc["src/parse.c", "sec_fixes_all"] == 0


def test_walk_forward_trains_only_on_closed_windows():
    rows = []
    for i, t in enumerate(pd.date_range("2021-01-01", "2023-01-01", freq="3MS", tz="UTC")):
        for j in range(200):
            rows.append({"cutoff": t, "label": int(j < 10), **{c: float((j * 7 + i) % 13) for c in FEATURE_COLUMNS}})
    preds = walk_forward(pd.DataFrame(rows), horizon_days=90, min_train_cutoffs=4)
    for t, g in preds.groupby("cutoff"):
        allowed = sum(1 for c in sorted({r["cutoff"] for r in rows}) if c + pd.Timedelta(days=90) <= t)
        assert g["n_train_cutoffs"].iloc[0] == allowed


def test_ranker_probabilities_are_valid():
    import numpy as np
    from foresight.forecast.backtest import ranker_probabilities
    from foresight.forecast.features import FEATURE_COLUMNS
    rng = np.random.default_rng(0)
    rows = []
    for c in pd.date_range("2022-01-01", periods=4, freq="3MS", tz="UTC"):
        for proj in ["a", "b"]:
            x = rng.normal(size=(200, len(FEATURE_COLUMNS)))
            df = pd.DataFrame(x, columns=FEATURE_COLUMNS)
            df["label"] = (x[:, 0] + rng.normal(scale=0.5, size=200) > 2.0).astype(int)
            rows.append(df.assign(cutoff=c, project=proj))
    data = pd.concat(rows, ignore_index=True)
    train, test = data[data.cutoff < data.cutoff.max()], data[data.cutoff == data.cutoff.max()]
    p = ranker_probabilities(train, test)
    assert p.shape == (len(test),) and (p >= 0).all() and (p <= 1).all()
    assert np.corrcoef(p, test[FEATURE_COLUMNS[0]])[0, 1] > 0.3
