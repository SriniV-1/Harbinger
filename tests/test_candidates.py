import pandas as pd

from foresight.forecast.candidates import C_FAMILY, allowed_extensions, filter_candidates

T = pd.Timestamp("2025-01-01", tz="UTC")


def fixes(rows):
    return pd.DataFrame(rows, columns=["sha", "fix_ts", "known_ts", "file"])


def test_drops_languages_never_fixed():
    fx = fixes([("a", T - pd.Timedelta(days=30), T - pd.Timedelta(days=20), "src/parse.c")])
    files = ["src/parse.c", "src/parse.h", "share/util/release.py", "build.sh"]
    assert filter_candidates(files, fx, T) == ["src/parse.c", "src/parse.h"]


def test_future_fix_does_not_widen_filter():
    fx = fixes([
        ("a", T - pd.Timedelta(days=30), T - pd.Timedelta(days=20), "src/parse.c"),
        ("b", T + pd.Timedelta(days=5), T + pd.Timedelta(days=6), "bind/x.py"),
        ("c", T - pd.Timedelta(days=5), T + pd.Timedelta(days=1), "bind/y.rs"),  # published after T
    ])
    assert ".py" not in allowed_extensions(fx, T)
    assert ".rs" not in allowed_extensions(fx, T)


def test_no_history_falls_back_to_c_family():
    assert allowed_extensions(fixes([]), T) == C_FAMILY
