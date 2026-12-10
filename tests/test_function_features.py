import pandas as pd

from foresight.code.graph import graph_features
from foresight.forecast.features import FEATURE_COLUMNS
from foresight.forecast.function_features import FUNCTION_FEATURES, build_function_features

T = pd.Timestamp("2025-01-01", tz="UTC")
D = pd.Timedelta(days=1)


def _inv():
    base = dict(start=1, end=10, n_params=1, cyclomatic=2, max_nesting=1, n_loops=0, n_calls=1,
                n_mem_calls=0, n_subscripts=0, n_ptr_ops=0, n_casts=0, n_gotos=0, is_static=False)
    rows = [
        dict(base, name="LLVMFuzzerTestOneInput", path="fuzz/f.c", loc=5, callees=["parse"], is_harness_file=True),
        dict(base, name="parse", path="src/p.c", loc=40, callees=["helper"], is_harness_file=False),
        dict(base, name="helper", path="src/p.c", loc=10, callees=[], is_harness_file=False),
    ]
    return pd.DataFrame(rows)


def _file_feats():
    ff = pd.DataFrame({"file": ["src/p.c"], **{c: [1.0] for c in FEATURE_COLUMNS}})
    return ff.assign(label=0)


def test_history_respects_publication_and_label_window():
    fn_fixes = pd.DataFrame([
        ("a", "src/p.c", "parse", T - 100 * D, T - 90 * D),   # known before T
        ("b", "src/p.c", "helper", T - 10 * D, T + 5 * D),    # committed before T, published after: unknown
        ("c", "src/p.c", "helper", T + 30 * D, T + 31 * D),   # in label window
        ("d", "src/p.c", "parse", T + 200 * D, T + 201 * D),  # after window
    ], columns=["sha", "path", "name", "fix_ts", "known_ts"])
    inv = _inv()
    out = build_function_features(inv, graph_features(inv), _file_feats(), fn_fixes, T).set_index("name")
    assert list(out.columns[3:-1]) == FUNCTION_FEATURES[1:] or set(FUNCTION_FEATURES) <= set(out.columns)
    assert "LLVMFuzzerTestOneInput" not in out.index
    assert out.loc["parse", "fn_sec_fixes_all"] == 1 and out.loc["helper", "fn_sec_fixes_all"] == 0
    assert out.loc["helper", "label"] == 1 and out.loc["parse", "label"] == 0
    assert out.loc["helper", "fuzz_dist"] == 2
