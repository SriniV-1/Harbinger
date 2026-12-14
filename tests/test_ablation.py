from harbinger.code.graph import GRAPH_FEATURES
from harbinger.code.propagate import PROPAGATED_COLUMNS
from harbinger.forecast.function_features import FUNCTION_FEATURES
from scripts.run_function_backtest import ablate


def test_reach_drops_only_reachability():
    full = list(FUNCTION_FEATURES) + PROPAGATED_COLUMNS
    out = ablate(full, ["reach"])
    assert not any("fuzz" in f or f == "proj_has_harness" for f in out)
    assert "pagerank" in out and "callee_mean_cyclomatic" in out
    assert "loc" in out


def test_graph_drops_all_graph_and_propagation():
    full = list(FUNCTION_FEATURES) + PROPAGATED_COLUMNS
    out = ablate(full, ["graph"])
    assert not set(out) & set(GRAPH_FEATURES) and not set(out) & set(PROPAGATED_COLUMNS)
    assert "loc" in out and "fn_sec_decay" in out
