import pandas as pd

from harbinger.pipeline import drop_bulk_fixes


def test_bulk_fix_commits_are_dropped():
    rows = [("big", f"lib/x{i}.c") for i in range(30)] + [("small", "src/a.c"), ("small", "src/b.c")]
    fx = pd.DataFrame(rows, columns=["sha", "file"])
    out = drop_bulk_fixes(fx, max_files=20)
    assert set(out["sha"]) == {"small"} and len(out) == 2
