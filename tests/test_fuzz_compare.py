import pandas as pd

from harbinger.fuzz.compare import compare


def _rows(bug, arm, finds, n, project="p"):
    return [{"project": project, "vuln_id": bug, "arm": arm, "found": i < finds} for i in range(n)]


def test_identical_setups_are_not_different():
    df = pd.DataFrame(_rows("b1", "x", 3, 6) + _rows("b1", "y", 3, 6) + _rows("b2", "x", 0, 6) + _rows("b2", "y", 0, 6))
    c = compare(df, "x", "y", n_perm=2000)
    assert (c.finds_a, c.finds_b, c.bugs, c.informative) == (3, 3, 2, 1)
    assert c.perm_p == 1.0 and c.cmh_p > 0.5


def test_consistent_gain_is_detected_and_strata_matter():
    rows = []
    for i in range(8):  # b finds every time, a about half the time, on 8 bugs
        rows += _rows(f"b{i}", "x", 3, 6) + _rows(f"b{i}", "y", 6, 6)
    c = compare(pd.DataFrame(rows), "x", "y", n_perm=5000)
    assert c.finds_b == 48 and c.finds_a == 24 and c.mh_odds_ratio == float("inf")
    assert c.cmh_p < 0.001 and c.perm_p < 0.001


def test_bugs_only_one_setup_ran_are_dropped():
    df = pd.DataFrame(_rows("b1", "x", 1, 3) + _rows("b1", "y", 2, 3) + _rows("b2", "y", 3, 3)
                      + _rows("b1", "y", 0, 3, project="q"))
    c = compare(df, "x", "y", n_perm=500)
    assert c.bugs == 1 and c.trials_b == 3
