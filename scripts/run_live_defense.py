"""Live defense vs static decoys on held-out networks.

Usage: python scripts/run_live_defense.py [--nets 20] [--runs 10] [--observe 0.5] [--p-trigger 0.5]
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from foresight.netsim.attackers import GreedyAttacker, PlannerAttacker, RandomAttacker  # noqa: E402
from foresight.netsim.defender import evaluate, place_stackelberg  # noqa: E402
from foresight.netsim.forecaster import train_forecaster  # noqa: E402
from foresight.netsim.generator import generate  # noqa: E402
from foresight.netsim.live_defense import last_host_scorer, model_scorer, random_scorer, run_live  # noqa: E402
from scripts.run_next_move import ppo_factory  # noqa: E402


def ci(p, n):
    h = 1.96 * np.sqrt(max(p * (1 - p), 1e-9) / n)
    return f"[{max(p - h, 0):.3f}, {min(p + h, 1):.3f}]"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--nets", type=int, default=20)
    ap.add_argument("--runs", type=int, default=10)
    ap.add_argument("--observe", type=float, default=0.5)
    ap.add_argument("--p-trigger", type=float, default=0.5)
    ap.add_argument("--budgets", type=int, nargs="+", default=[1, 3])
    ap.add_argument("--ppo", default="results/netsim/attacker_v2_round2.pt")
    ap.add_argument("--out", default="results/netsim")
    args = ap.parse_args()
    t0 = time.time()
    seen = [PlannerAttacker, GreedyAttacker]
    clf = train_forecaster([generate(seed=s) for s in range(40)], seen, 10, observe=args.observe)
    print(f"forecaster trained ({time.time()-t0:.0f}s)", flush=True)
    nets = [generate(seed=1000 + i) for i in range(args.nets)]
    attackers = {"planner (seen type)": PlannerAttacker, "PPO-trained (unseen)": ppo_factory(Path(args.ppo)),
                 "random (unseen)": RandomAttacker}
    scorers = {"Live: Foresight forecaster": model_scorer(clf), "Live: stay near last host": last_host_scorer,
               "Live: random hosts": random_scorer}
    rows = []
    for k in args.budgets:
        static = [place_stackelberg(net, k, seed=i) for i, net in enumerate(nets)]
        for an, atk in attackers.items():
            res = [evaluate(net, static[i], population=[atk], runs=args.runs, seed=i) for i, net in enumerate(nets)]
            c, w = np.mean([r["caught"] for r in res]), np.mean([r["attacker_won"] for r in res])
            n = args.nets * args.runs
            rows.append({"budget": k, "attacker": an, "defense": "Static: Stackelberg decoys",
                         "caught": c, "95% CI": ci(c, n), "attacker won": w})
            for sn, sc in scorers.items():
                out = [run_live(net, atk(seed=s), sc, k=k, p_trigger=args.p_trigger, observe=args.observe,
                                seed=1_000_003 * i + s)
                       for i, net in enumerate(nets) for s in range(args.runs)]
                c = np.mean([o.caught_by_tripwire for o in out])
                rows.append({"budget": k, "attacker": an, "defense": sn, "caught": c, "95% CI": ci(c, len(out)),
                             "attacker won": np.mean([o.won for o in out])})
            print(f"  k={k} {an} done ({time.time()-t0:.0f}s)", flush=True)
    res = pd.DataFrame(rows)
    res.to_csv(Path(args.out) / "live_defense.csv", index=False)
    md = ["# Live defense: tripwires moved one step ahead vs static decoys", "",
          f"{args.nets} held-out networks x {args.runs} intrusions per attacker. Live defenses see "
          f"{args.observe:.0%} of attacker actions, re-arm `budget` tripwires after each one they see, and a "
          f"tripwire fires with probability {args.p_trigger:.0%} when touched. Static Stackelberg decoys are placed "
          "before the attack against planner+greedy and always fire when touched. The forecaster was trained on "
          "planner+greedy only.", "",
          res.to_markdown(index=False, floatfmt=".3f"), ""]
    (Path(args.out) / "live_defense_summary.md").write_text("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
