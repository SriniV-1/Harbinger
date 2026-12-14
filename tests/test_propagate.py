import numpy as np
import pandas as pd

from harbinger.code.propagate import PROPAGATE, PROPAGATED_COLUMNS, propagated_features


def test_propagation_directions():
    rows = pd.DataFrame(0.0, index=range(4), columns=PROPAGATE)
    rows.loc[0, "fn_sec_decay"] = 5.0      # 0 calls 1, 1 calls 2, 3 calls 1
    edges = np.array([[0, 1], [1, 2], [3, 1]])
    f = propagated_features(rows, edges)
    assert set(PROPAGATED_COLUMNS) == set(f.columns)
    assert f.loc[1, "caller_max_fn_sec_decay"] == 5.0
    assert f.loc[1, "caller_mean_fn_sec_decay"] == 2.5
    assert f.loc[0, "callee_max_fn_sec_decay"] == 0.0
    assert f.loc[2, "hop2_mean_fn_sec_decay"] == 2.5   # 2-hop neighbors of 2: {0, 3}
