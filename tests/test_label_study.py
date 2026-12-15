import numpy as np
import pandas as pd

from scripts.label_study import definitions


def test_definitions_union_and_intersection():
    p = pd.DataFrame({"label": [1, 0, 1, 0], "patch_label": [1, 1, 0, 0]})
    d = definitions(p)
    assert d["crash"].tolist() == [True, False, True, False]
    assert d["patch"].tolist() == [True, True, False, False]
    assert d["either"].tolist() == [True, True, True, False]
    assert d["both"].tolist() == [True, False, False, False]
    assert all(isinstance(v, np.ndarray) for v in d.values())
