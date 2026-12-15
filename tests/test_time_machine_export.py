import numpy as np
import pandas as pd

from harbinger.forecast.metrics import _top_k
from scripts.export_time_machine import rank_within


def test_ranks_match_backtest_top_k_with_ties():
    rng = np.random.default_rng(0)
    g = pd.DataFrame({"s": rng.integers(0, 4, 200).astype(float)})  # heavy ties
    r = rank_within(g, "s")
    assert sorted(r) == list(range(1, 201))
    for k in (1, 2, 10, 37):
        assert set(np.flatnonzero(r <= k)) == set(_top_k(g, "s", k).index)
