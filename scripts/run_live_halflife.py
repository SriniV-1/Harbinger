"""Live-defense half-life: how many practice attacks does a learning attacker need
to evade tripwires that move one step ahead of it?

Same protocol as scripts/run_halflife.py (static decoys): a fresh PPO attacker
practices against defended training networks; at each checkpoint we measure how
often it is caught on held-out networks defended the same way.
Defender: k tripwires re-armed after every observed action, from the next-move
forecaster (trained once on scripted attackers, never on this attacker) or from
the 'stay near last host' rule.
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from foresight.netsim.attackers import GreedyAttacker, PlannerAttacker  # noqa: E402
from foresight.netsim.forecaster import train_forecaster  # noqa: E402
from foresight.netsim.generator import generate  # noqa: E402
from foresight.netsim.learned import LearnedAttacker, PolicyNet, episode_reward, ppo_update  # noqa: E402
from foresight.netsim.live_defense import last_host_scorer, model_scorer, run_live  # noqa: E402
from scripts.run_halflife import CHECKPOINTS, half_life  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1])
    ap.add_argument("--k", type=int, default=3)
    ap.add_argument("--observe", type=float, default=0.5)
    ap.add_argument("--p-trigger", type=float, default=0.5)
    ap.add_argument("--train-nets", type=int, default=40)
    ap.add_argument("--test-nets", type=int, default=15)
    ap.add_argument("--runs", type=int, default=8)
    ap.add_argument("--eps", type=int, default=24)
    ap.add_argument("--checkpoints", type=int, nargs="+", default=CHECKPOINTS)
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--out", default="results/netsim")
    args = ap.parse_args()
    torch.set_num_threads(args.threads)
    t0 = time.time()
    clf = train_forecaster([generate(seed=100 + s) for s in range(40)], [PlannerAttacker, GreedyAttacker], 10,
                           observe=args.observe)
    train = [generate(seed=i) for i in range(args.train_nets)]
    test = [generate(seed=5000 + i) for i in range(args.test_nets)]
    defenses = {"live: forecaster": model_scorer(clf), "live: stay near last host": last_host_scorer}

    def play(pol, net, sc, s):
        a = LearnedAttacker(pol, seed=s)
        o = run_live(net, a, sc, k=args.k, p_trigger=args.p_trigger, observe=args.observe, seed=s)
        return a, o

    rows = []
    for dname, sc in defenses.items():
        for seed in args.seeds:
            torch.manual_seed(seed)
            rng = np.random.default_rng(seed)
            pol = PolicyNet()
            opt = torch.optim.Adam(pol.parameters(), lr=3e-3)
            done = 0
            for cp in args.checkpoints:
                while done < cp:
                    batch = []
                    for _ in range(args.eps):
                        s = int(rng.integers(1 << 31))
                        a, o = play(pol, train[int(rng.integers(len(train)))], sc, s)
                        batch.append((a.trace, episode_reward(o)))
                    ppo_update(pol, opt, batch)
                    done += args.eps
                outs = [play(pol, net, sc, 7_000 + seed + 100 * k + r)[1]
                        for k, net in enumerate(test) for r in range(args.runs)]
                rows.append({"defense": dname, "seed": seed, "episodes": cp,
                             "caught": float(np.mean([o.caught_by_tripwire for o in outs])),
                             "attacker_won": float(np.mean([o.won for o in outs]))})
                print(rows[-1], f"{time.time()-t0:.0f}s", flush=True)
    df = pd.DataFrame(rows)
    out = Path(args.out)
    df.to_csv(out / "live_halflife.csv", index=False)
    mean = df.groupby(["defense", "episodes"]).agg(caught=("caught", "mean"), caught_sd=("caught", "std"),
                                                   attacker_won=("attacker_won", "mean")).reset_index()
    hl = {d: [half_life(g.sort_values("episodes")) for _, g in df[df.defense == d].groupby("seed")] for d in defenses}
    lines = ["# Live-defense half-life", "",
             f"{args.k} tripwires re-armed after each observed action (defender sees {args.observe:.0%} of actions, "
             f"tripwire fires {args.p_trigger:.0%} of the time). A fresh PPO attacker practices against it; catch rate "
             f"on {args.test_nets} held-out networks x {args.runs} intrusions at each practice budget (seeds {args.seeds}). "
             "Compare with static decoys in halflife_summary.md.", "",
             mean.to_markdown(index=False, floatfmt=".3f"), "",
             "Half-life (practice attacks until the catch rate halves), per seed:", ""]
    lines += [f"- {d}: {', '.join(f'{v:.0f}' for v in vals)}" for d, vals in hl.items()]
    (out / "live_halflife_summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
