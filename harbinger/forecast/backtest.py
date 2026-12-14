"""Walk-forward backtest: train only on the past, forecast the next 90 days, repeat.

For an evaluation cutoff T, a training cutoff T' is allowed only if its whole
label window has closed before T (T' + horizon <= T). Nothing the model sees
could have been known at T.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier, LGBMRanker
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression

from .features import FEATURE_COLUMNS

BASELINES = {
    "p_fixhist": ["sec_fixes_all"],  # rank by past security-fix count
    "p_churn": ["n_commits_365"],    # rank by recent code churn
}


def _logit_baseline(train: pd.DataFrame, test: pd.DataFrame, cols: list[str]) -> np.ndarray:
    x_tr = np.log1p(train[cols].to_numpy(float))
    x_te = np.log1p(test[cols].to_numpy(float))
    model = LogisticRegression(max_iter=1000).fit(x_tr, train["label"])
    return model.predict_proba(x_te)[:, 1]


def _model(seed: int) -> LGBMClassifier:
    return LGBMClassifier(
        n_estimators=300, learning_rate=0.03, num_leaves=15, min_child_samples=50,
        subsample=0.8, subsample_freq=1, colsample_bytree=0.8, reg_lambda=1.0,
        random_state=seed, verbose=-1,
    )


def _ranker(seed: int) -> LGBMRanker:
    return LGBMRanker(
        objective="lambdarank", n_estimators=300, learning_rate=0.03, num_leaves=15,
        min_child_samples=50, subsample=0.8, subsample_freq=1, colsample_bytree=0.8,
        reg_lambda=1.0, lambdarank_truncation_level=200, label_gain=[0, 1],
        random_state=seed, verbose=-1,
    )


def _fit_ranker(train: pd.DataFrame, seed: int) -> LGBMRanker | None:
    """LambdaRank over (project, cutoff) groups; groups with no positive carry no signal."""
    train = train.sort_values(["cutoff", "project"])
    has_pos = train.groupby(["cutoff", "project"])["label"].transform("max") > 0
    train = train[has_pos]
    if train["label"].sum() < 20:
        return None
    groups = train.groupby(["cutoff", "project"], sort=False).size().to_numpy()
    return _ranker(seed).fit(train[FEATURE_COLUMNS], train["label"], group=groups)


def ranker_probabilities(train: pd.DataFrame, test: pd.DataFrame, seed: int = 0) -> np.ndarray:
    """Rank with LambdaRank, then map scores to probabilities with isotonic regression.

    The calibrator is fit on the latest training cutoff, scored by a ranker that
    never saw it, so the probabilities are out-of-sample. The final ranker is then
    refit on all training cutoffs (isotonic is monotone, so ranking is unchanged).
    """
    cutoffs = sorted(train["cutoff"].unique())
    calib, fit_part = train[train["cutoff"] == cutoffs[-1]], train[train["cutoff"] != cutoffs[-1]]
    ranker = _fit_ranker(fit_part, seed) if len(cutoffs) > 1 else None
    full = _fit_ranker(train, seed)
    if full is None:
        return np.full(len(test), train["label"].mean())
    iso = IsotonicRegression(out_of_bounds="clip", y_min=0.0, y_max=1.0)
    if ranker is not None and calib["label"].sum() > 0:
        iso.fit(ranker.predict(calib[FEATURE_COLUMNS]), calib["label"])
    else:
        iso.fit(full.predict(train[FEATURE_COLUMNS]), train["label"])
    # Small rank-preserving tiebreak so isotonic plateaus keep the ranker's order.
    s = full.predict(test[FEATURE_COLUMNS])
    p = iso.predict(s)
    span = (s - s.min()) / (np.ptp(s) or 1.0)
    return np.clip(p + 1e-6 * span, 0.0, 1.0)


def fit_predict(
    train: pd.DataFrame, test: pd.DataFrame, seed: int = 0, with_ranker: bool = False
) -> pd.DataFrame:
    """Train the model and both baselines on `train`; add their probabilities to `test`."""
    test = test.copy()
    for name, cols in BASELINES.items():
        test[name] = _logit_baseline(train, test, cols)
    clf = _model(seed).fit(train[FEATURE_COLUMNS], train["label"])
    test["p_model"] = clf.predict_proba(test[FEATURE_COLUMNS])[:, 1]
    if with_ranker:
        test["p_rank"] = ranker_probabilities(train, test, seed)
    return test


def walk_forward(
    dataset: pd.DataFrame,
    horizon_days: int = 90,
    min_train_cutoffs: int = 4,
    seed: int = 0,
    with_ranker: bool = False,
) -> pd.DataFrame:
    """Return test rows for every evaluable cutoff with model and baseline probabilities."""
    cutoffs = sorted(dataset["cutoff"].unique())
    horizon = pd.Timedelta(days=horizon_days)
    outputs = []
    for t in cutoffs:
        train_cutoffs = [c for c in cutoffs if c + horizon <= t]
        if len(train_cutoffs) < min_train_cutoffs:
            continue
        train = dataset[dataset["cutoff"].isin(train_cutoffs)]
        test = dataset[dataset["cutoff"] == t]
        if train["label"].sum() < 20 or test.empty:
            continue
        test = fit_predict(train, test, seed, with_ranker)
        test["n_train_cutoffs"] = len(train_cutoffs)
        outputs.append(test)
    return pd.concat(outputs, ignore_index=True) if outputs else pd.DataFrame()


def feature_importance(dataset: pd.DataFrame, seed: int = 0) -> pd.Series:
    """Gain importance of a model trained on every cutoff (for explanation only)."""
    clf = _model(seed).fit(dataset[FEATURE_COLUMNS], dataset["label"])
    gain = clf.booster_.feature_importance(importance_type="gain")
    return pd.Series(gain, index=FEATURE_COLUMNS).sort_values(ascending=False)
