import numpy as np
import pandas as pd

from scripts.run_function_backtest import BASELINES, walk_forward


def _data(seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    for q, t in enumerate(pd.date_range("2022-01-01", periods=8, freq="QS")):
        n = 1500
        loc = rng.integers(3, 400, n)
        x = rng.normal(size=n)
        # Small functions with high x get fixed: an effort-aware model should learn it.
        p = 1 / (1 + np.exp(-(2.5 * x - 0.01 * loc - 3)))
        rows.append(pd.DataFrame({"path": "a.c", "name": [f"f{i}" for i in range(n)], "label": rng.random(n) < p,
                                  "project": "p", "cutoff": t, "loc": loc, "x": x}))
    d = pd.concat(rows, ignore_index=True)
    d["label"] = d["label"].astype(int)
    for cols in BASELINES.values():
        for c in cols:
            if c not in d:
                d[c] = 0.0
    d["cyclomatic"] = d["loc"] / 10
    return d


def test_loc_weighted_models_are_added_and_leak_free():
    preds = walk_forward(_data(), horizon=90, features=["loc", "x"], loc_powers=(0.5, 1.0), min_train=2)
    for c in ("p_model", "p_model_lw0.5", "p_model_lw1"):
        assert c in preds and preds[c].between(0, 1).all()
    # Only cutoffs with at least min_train earlier quarters (whose horizon ended) are scored.
    assert preds["cutoff"].min() == pd.Timestamp("2022-07-01")  # Jan + Apr, both horizons over
    assert "loc" in preds and "x" not in preds


def test_ranker_column_ranks_within_forecast_and_ignores_future_labels():
    d = _data()
    preds = walk_forward(d, horizon=90, features=["loc", "x"], min_train=2, ranker=True)
    assert "p_rank" in preds and preds["p_rank"].notna().all()
    # The ranker should order functions much like the classifier does.
    assert preds["p_rank"].corr(preds["p_model"], method="spearman") > 0.5
    # Labels of the test quarter and later must not move its scores.
    t = pd.Timestamp("2022-07-01")
    d2 = d.copy()
    d2.loc[d2["cutoff"] >= t, "label"] = 1 - d2.loc[d2["cutoff"] >= t, "label"]
    p2 = walk_forward(d2, horizon=90, features=["loc", "x"], min_train=2, ranker=True)
    a, b = preds[preds["cutoff"] == t], p2[p2["cutoff"] == t]
    np.testing.assert_allclose(a["p_rank"].to_numpy(), b["p_rank"].to_numpy())


def test_seed_ensemble_is_a_mean_of_probabilities_and_leak_free():
    d = _data()
    one = walk_forward(d, horizon=90, features=["loc", "x"], min_train=2)
    ens = walk_forward(d, horizon=90, features=["loc", "x"], min_train=2, n_seeds=3)
    assert ens["p_model"].between(0, 1).all()
    assert not np.allclose(one["p_model"], ens["p_model"])
    # baselines and rows are unchanged by the ensemble
    np.testing.assert_allclose(one["p_fnhist"], ens["p_fnhist"])
    t = pd.Timestamp("2022-07-01")
    d2 = d.copy()
    d2.loc[d2["cutoff"] >= t, "label"] = 0
    e2 = walk_forward(d2, horizon=90, features=["loc", "x"], min_train=2, n_seeds=3)
    np.testing.assert_allclose(ens.loc[ens["cutoff"] == t, "p_model"], e2.loc[e2["cutoff"] == t, "p_model"])
