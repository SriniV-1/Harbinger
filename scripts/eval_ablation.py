"""Ablation: how much do call-graph and fuzz-reachability features add?

Run after:
  python scripts/run_function_backtest.py --propagate
  python scripts/run_function_backtest.py --propagate --drop reach
  python scripts/run_function_backtest.py --propagate --drop graph
Each variant is compared to the full model on the same rows (paired cluster bootstrap).
"""
import numpy as np
import pandas as pd

from harbinger.forecast.metrics import bootstrap_recall_diff, recall_at_effort, recall_at_top

FD = ".cache/fdata/"
full = pd.read_pickle(FD + "predictions_propagated.pkl")
rows, cis = [], []
for name, tag in [("Full model", None), ("No fuzz reachability", "_propagated_no_reach"),
                  ("No call graph at all", "_propagated_no_graph")]:
    p = full.copy()
    if tag:
        v = pd.read_pickle(FD + f"predictions{tag}.pkl")
        assert (v["path"].to_numpy() == p["path"].to_numpy()).all()
        p["p_variant"] = v["p_model"].to_numpy()
    else:
        p["p_variant"] = p["p_model"]
    p["p_variant_line"] = p["p_variant"] / np.maximum(p["loc"].to_numpy(float), 1)
    rows.append({"features": name, "top 1%": recall_at_top(p, "p_variant", 0.01),
                 "top 5%": recall_at_top(p, "p_variant", 0.05),
                 "per line @ 20% of lines": recall_at_effort(p, "p_variant_line", 0.20)})
    if tag:
        p["p_full_line"] = p["p_model"] / np.maximum(p["loc"].to_numpy(float), 1)
        for lab, a, b, f, eff in [("top 1%", "p_model", "p_variant", 0.01, None),
                                  ("top 5%", "p_model", "p_variant", 0.05, None),
                                  ("20% of lines", "p_full_line", "p_variant_line", 0.20, "loc")]:
            r = bootstrap_recall_diff(p, a, b, f, effort_col=eff)
            cis.append({"removed": name, "metric": lab, "full minus ablated": r["diff"],
                        "95% CI": f"[{r['ci_low']:+.3f}, {r['ci_high']:+.3f}]"})
out = "\n".join(["# Ablation: call-graph and reachability features", "",
                 pd.DataFrame(rows).to_markdown(index=False, floatfmt=".3f"), "",
                 "Positive = the full model is better (paired cluster bootstrap over project-quarters).", "",
                 pd.DataFrame(cis).to_markdown(index=False, floatfmt="+.3f"), ""])
open("results/functions/ablation.md", "w").write(out)
print(out)
