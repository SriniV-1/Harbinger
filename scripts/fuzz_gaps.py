"""Fuzz-gap map: which high-risk functions can no fuzz harness reach?

Uses the function backtest's latest forecast date. For each project, functions
are ranked by forecast per line (the line-budget ranking); among the top 2%,
we report the share reachable from any harness (in-repo, oss-fuzz or sidecar)
and list the highest-risk unreachable ones: candidates for new harnesses.
How reachability is computed: name-resolved call graph (see harbinger/code/graph.py),
so 'unreachable' can also mean 'reached through a function pointer'.
"""
from __future__ import annotations

import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from harbinger.pipeline import load_config  # noqa: E402

TOP = 0.02


def main():
    cfg = load_config("configs/projects.yaml")
    preds = pd.read_pickle(".cache/fdata/predictions_propagated.pkl")
    last = preds["cutoff"].max()
    p = preds[preds["cutoff"] == last].copy()
    reach = []
    for url in cfg["projects"]:
        d = pickle.loads(Path(".cache/fdata", url.split("github.com/")[-1].replace("/", "__") + ".pkl").read_bytes())
        if len(d):
            reach.append(d[d["cutoff"] == last][["project", "path", "name", "fuzz_reachable", "proj_has_harness"]])
    r = pd.concat(reach, ignore_index=True)
    assert len(r) == len(p)
    p = p.reset_index(drop=True)
    p[["fuzz_reachable", "proj_has_harness"]] = r[["fuzz_reachable", "proj_has_harness"]].to_numpy()
    p["risk_per_line"] = p["p_model"] / np.maximum(p["loc"], 1)
    rows, gaps = [], []
    for proj, g in p.groupby("project"):
        k = max(1, int(np.ceil(TOP * len(g))))
        top = g.nlargest(k, "risk_per_line")
        rows.append({"project": proj, "functions": len(g), "top 2%": k,
                     "reachable (all functions)": g["fuzz_reachable"].mean(),
                     "reachable (top 2%)": top["fuzz_reachable"].mean()})
        gaps.append(top[top["fuzz_reachable"] == 0].nlargest(5, "risk_per_line")
                    [["project", "path", "name", "loc", "p_model"]])
    t = pd.DataFrame(rows).sort_values("reachable (top 2%)")
    gl = pd.concat(gaps, ignore_index=True)
    lines = [f"# Fuzz-gap map (forecast date {last.date()})", "",
             "Share of functions a fuzz harness can reach, overall and among each project's top 2% by forecast per line.", "",
             t.to_markdown(index=False, floatfmt=".3f"), "",
             f"Overall: {p['fuzz_reachable'].mean():.1%} of all functions reachable; "
             f"{np.mean([r['reachable (top 2%)'] for r in rows]):.1%} of top-2% functions (mean over projects).", "",
             "## Highest-risk unreachable functions (up to 5 per project): candidates for new harnesses", "",
             gl.to_markdown(index=False, floatfmt=".4f"), ""]
    Path("results/fuzz").mkdir(parents=True, exist_ok=True)
    Path("results/fuzz/gaps.md").write_text("\n".join(lines))
    gl.to_csv("results/fuzz/gap_targets.csv", index=False)
    print("\n".join(lines[:30]))


if __name__ == "__main__":
    main()
