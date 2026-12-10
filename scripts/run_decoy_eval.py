"""Compare decoy placement strategies on held-out simulated networks.

Usage: python scripts/run_decoy_eval.py [--networks 30] [--budgets 1 2 3]
Writes results/netsim/decoy_summary.md.
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from foresight.netsim.defender import STRATEGIES, evaluate  # noqa: E402
from foresight.netsim.generator import generate  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--networks", type=int, default=30)
    ap.add_argument("--budgets", type=int, nargs="+", default=[1, 2, 3])
    ap.add_argument("--runs", type=int, default=30)
    ap.add_argument("--out", default="results/netsim")
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for i in range(args.networks):
        net = generate(seed=1000 + i)  # held out from any tuning seeds
        base = evaluate(net, [], runs=args.runs, seed=i)
        rows.append({"network": i, "strategy": "none", "budget": 0, **base})
        for b in args.budgets:
            for name, fn in STRATEGIES.items():
                t0 = time.time()
                decoys = fn(net, b, seed=i)
                # evaluation seed differs from placement seed: no peeking at the test episodes
                r = evaluate(net, decoys, runs=args.runs, seed=10_000 + i)
                rows.append({"network": i, "strategy": name, "budget": b, **r, "secs": time.time() - t0})
        print(f"network {i} done", flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(out / "decoy_eval.csv", index=False)
    summ = df.groupby(["budget", "strategy"]).agg(
        caught=("caught", "mean"), caught_se=("caught", lambda x: x.std() / np.sqrt(len(x))),
        attacker_won=("attacker_won", "mean"), secs=("secs", "mean")).reset_index()
    lines = ["# Decoy placement vs simulated attackers", "",
             f"{args.networks} held-out networks, attackers: BloodHound-style planner and greedy, "
             f"{args.runs} episodes per attacker per network, random entry points.", "",
             summ.to_markdown(index=False, floatfmt=".3f"), ""]
    (out / "decoy_summary.md").write_text("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
