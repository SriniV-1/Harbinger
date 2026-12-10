"""Attacker vs defender self-play.

Round 0: defender places Stackelberg decoys against the scripted attackers
(planner, greedy). Then repeat:
  1. train the learning attacker with PPO on defended training networks
  2. defender re-places decoys against a population that includes the learned attacker
  3. evaluate everyone on held-out networks
Writes results/netsim/selfplay_summary.md.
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
from foresight.netsim.defender import REALISTIC, apply, place_random, place_stackelberg  # noqa: E402
from foresight.netsim.env import AttackEnv  # noqa: E402
from foresight.netsim.generator import generate  # noqa: E402
from foresight.netsim.learned import LearnedAttacker, PolicyNet, episode_reward, ppo_update  # noqa: E402


def frozen(policy: PolicyNet):
    class Frozen(LearnedAttacker):
        def __init__(self, seed: int = 0):
            super().__init__(policy, seed=seed)
    Frozen.name = "learned"
    return Frozen


def train_attacker(policy, nets, iters, eps_per_iter, seed):
    opt = torch.optim.Adam(policy.parameters(), lr=3e-3)
    rng = np.random.default_rng(seed)
    hist = []
    for it in range(iters):
        batch, wins, caught = [], 0, 0
        for _ in range(eps_per_iter):
            net = nets[int(rng.integers(len(nets)))]
            s = int(rng.integers(1 << 31))
            att = LearnedAttacker(policy, seed=s)
            out = AttackEnv(net, seed=s).run(att)
            batch.append((att.trace, episode_reward(out)))
            wins += out.won
            caught += out.caught_by_decoy
        ppo_update(policy, opt, batch)
        hist.append((it, wins / eps_per_iter, caught / eps_per_iter))
        if it % 10 == 0:
            print(f"    iter {it}: win {wins / eps_per_iter:.2f} caught {caught / eps_per_iter:.2f}", flush=True)
    return hist


def evaluate_all(test_nets, placements, attackers, runs, seed):
    rows = []
    for name, cls in attackers.items():
        for strat, decoy_lists in placements.items():
            won = caught = n = 0
            for k, (net, decoys) in enumerate(zip(test_nets, decoy_lists)):
                dnet = apply(net, decoys)
                for r in range(runs):
                    s = seed + 1000 * k + r
                    out = AttackEnv(dnet, seed=s).run(cls(seed=s))
                    won += out.won
                    caught += out.caught_by_decoy
                    n += 1
            rows.append({"attacker": name, "decoys": strat, "attacker_won": won / n, "caught": caught / n})
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--train-nets", type=int, default=40)
    ap.add_argument("--test-nets", type=int, default=15)
    ap.add_argument("--budget", type=int, default=3)
    ap.add_argument("--rounds", type=int, default=2)
    ap.add_argument("--iters", type=int, default=60)
    ap.add_argument("--eps", type=int, default=24)
    ap.add_argument("--runs", type=int, default=12)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default="results/netsim")
    ap.add_argument("--realistic", action="store_true", help="decoys without the obvious tells")
    ap.add_argument("--tag", default="")
    args = ap.parse_args()
    REALISTIC["on"] = args.realistic
    torch.manual_seed(args.seed)
    torch.set_num_threads(4)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    train_base = [generate(seed=i) for i in range(args.train_nets)]
    test_base = [generate(seed=5000 + i) for i in range(args.test_nets)]
    population = [PlannerAttacker, GreedyAttacker]
    policy = PolicyNet()
    results = []
    for rnd in range(args.rounds + 1):
        t0 = time.time()
        pop = tuple(population)
        train_dec = [place_stackelberg(n, args.budget, seed=i, population=pop, runs=4)
                     for i, n in enumerate(train_base)]
        test_dec = [place_stackelberg(n, args.budget, seed=i, population=pop, runs=4)
                    for i, n in enumerate(test_base)]
        rand_dec = [place_random(n, args.budget, seed=i) for i, n in enumerate(test_base)]
        print(f"round {rnd}: decoys placed vs {[c.name for c in pop]} in {time.time() - t0:.0f}s", flush=True)
        if rnd > 0 or True:
            # attacker adapts to this round's defender (half defended, half undefended networks)
            nets = [apply(n, d) for n, d in zip(train_base, train_dec)] + train_base[: args.train_nets // 2]
            t0 = time.time()
            train_attacker(policy, nets, args.iters, args.eps, args.seed + rnd)
            print(f"  attacker trained in {time.time() - t0:.0f}s", flush=True)
        learned_cls = frozen(policy)
        res = evaluate_all(test_base, {"stackelberg": test_dec, "random": rand_dec, "none": [[]] * len(test_base)},
                           {"planner": PlannerAttacker, "greedy": GreedyAttacker, "learned": learned_cls},
                           args.runs, seed=77_000 + rnd)
        res.insert(0, "round", rnd)
        results.append(res)
        print(res.to_string(index=False), flush=True)
        torch.save(policy.state_dict(), out / f"attacker{args.tag}_round{rnd}.pt")
        # defender's next round plans against the learned attacker too (frozen copy)
        snap = PolicyNet()
        snap.load_state_dict(policy.state_dict())
        population = [PlannerAttacker, GreedyAttacker, frozen(snap)]
    df = pd.concat(results, ignore_index=True)
    df.to_csv(out / f"selfplay{args.tag}.csv", index=False)
    lines = ["# Attacker vs defender self-play", "",
             f"Budget {args.budget} decoys; {args.train_nets} training and {args.test_nets} held-out networks; "
             f"PPO attacker, {args.iters} iterations x {args.eps} episodes per round. "
             f"Decoys: {'realistic (no obvious tells)' if args.realistic else 'basic'}.",
             "Round r: the defender places decoys against the attackers known after round r-1 "
             "(round 0: scripted only), then the learned attacker trains against those decoys.", "",
             df.to_markdown(index=False, floatfmt=".3f"), ""]
    (out / f"selfplay{args.tag}_summary.md").write_text("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
