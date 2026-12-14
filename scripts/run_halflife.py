"""Deception half-life: how many practice attacks does an attacker need to learn
to evade a defender's decoys?

A fresh PPO attacker trains against networks defended with a fixed decoy
strategy. At checkpoints along its practice budget (episodes), we measure how
often it is caught on held-out networks defended the same way. The budget at
which the catch rate halves is the deception half-life.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from harbinger.netsim.defender import REALISTIC, apply, place_random, place_stackelberg  # noqa: E402
from harbinger.netsim.env import AttackEnv  # noqa: E402
from harbinger.netsim.generator import generate  # noqa: E402
from harbinger.netsim.learned import LearnedAttacker, PolicyNet, episode_reward, ppo_update  # noqa: E402

CHECKPOINTS = [0, 48, 96, 192, 480, 960, 1920]


def evaluate(policy, nets, runs, seed):
    caught = won = n = 0
    for k, net in enumerate(nets):
        for r in range(runs):
            s = seed + 100 * k + r
            o = AttackEnv(net, seed=s).run(LearnedAttacker(policy, seed=s))
            caught += o.caught_by_decoy
            won += o.won
            n += 1
    return caught / n, won / n


def half_life(df: pd.DataFrame) -> float:
    """First practice budget where catch rate <= half its starting value (linear interpolation)."""
    c0 = df["caught"].iloc[0]
    if c0 <= 0:
        return float("nan")
    for (e1, c1), (e2, c2) in zip(df[["episodes", "caught"]].values[:-1], df[["episodes", "caught"]].values[1:]):
        if c2 <= c0 / 2 < c1 or c2 <= c0 / 2 == c1:
            return float(e1 + (c1 - c0 / 2) / max(c1 - c2, 1e-9) * (e2 - e1))
    return float("inf")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    ap.add_argument("--budget", type=int, default=3)
    ap.add_argument("--train-nets", type=int, default=40)
    ap.add_argument("--test-nets", type=int, default=15)
    ap.add_argument("--runs", type=int, default=8)
    ap.add_argument("--eps", type=int, default=24)
    ap.add_argument("--out", default="results/netsim")
    ap.add_argument("--threads", type=int, default=4)
    args = ap.parse_args()
    REALISTIC["on"] = True
    torch.set_num_threads(args.threads)
    out = Path(args.out)
    train = [generate(seed=i) for i in range(args.train_nets)]
    test = [generate(seed=5000 + i) for i in range(args.test_nets)]
    strategies = {
        "stackelberg": lambda n, i: place_stackelberg(n, args.budget, seed=i, runs=4),
        "random": lambda n, i: place_random(n, args.budget, seed=i),
    }
    rows = []
    for sname, place in strategies.items():
        dtrain = [apply(n, place(n, i)) for i, n in enumerate(train)]
        dtest = [apply(n, place(n, 100 + i)) for i, n in enumerate(test)]
        for seed in args.seeds:
            torch.manual_seed(seed)
            rng = np.random.default_rng(seed)
            pol = PolicyNet()
            opt = torch.optim.Adam(pol.parameters(), lr=3e-3)
            done = 0
            for cp in CHECKPOINTS:
                while done < cp:
                    batch = []
                    for _ in range(args.eps):
                        s = int(rng.integers(1 << 31))
                        a = LearnedAttacker(pol, seed=s)
                        o = AttackEnv(dtrain[int(rng.integers(len(dtrain)))], seed=s).run(a)
                        batch.append((a.trace, episode_reward(o)))
                    ppo_update(pol, opt, batch)
                    done += args.eps
                c, w = evaluate(pol, dtest, args.runs, 7_000 + seed)
                rows.append({"strategy": sname, "seed": seed, "episodes": cp, "caught": c, "attacker_won": w})
                print(rows[-1], flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(out / "halflife.csv", index=False)
    mean = df.groupby(["strategy", "episodes"]).agg(caught=("caught", "mean"), caught_sd=("caught", "std"),
                                                    attacker_won=("attacker_won", "mean")).reset_index()
    hl = {s: [half_life(g.sort_values("episodes")) for _, g in df[df.strategy == s].groupby("seed")]
          for s in strategies}
    lines = ["# Deception half-life", "",
             f"Realistic decoys, budget {args.budget}. A fresh PPO attacker practices against defended networks; "
             f"catch rate measured on {args.test_nets} held-out networks at each practice budget "
             f"(seeds {args.seeds}).", "",
             mean.to_markdown(index=False, floatfmt=".3f"), "",
             "Half-life (practice attacks until the catch rate halves), per seed:", ""]
    lines += [f"- {s}: {', '.join(f'{v:.0f}' for v in vals)}" for s, vals in hl.items()]
    (out / "halflife_summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
