"""Stronger attacker vs live defense: curriculum training, and a defender that adapts too.

The attacker practises against live tripwires whose firing probability rises in
stages (default 0% -> 10% -> 25% -> 50%), so it can first learn to win and then
learn to win quietly. Two defenders:
- fixed: forecaster trained once on scripted attackers;
- retraining: after every stage, the forecaster is refit on scripted intrusions
  plus intrusions by the current attacker, seen at the same partial visibility
  (recorded on undefended copies of the training networks).
After each stage both are scored at the full firing probability on held-out networks.
"""
from __future__ import annotations

import argparse
import copy
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from lightgbm import LGBMClassifier

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from foresight.netsim.attackers import GreedyAttacker, PlannerAttacker  # noqa: E402
from foresight.netsim.forecaster import FEATURES, record  # noqa: E402
from foresight.netsim.generator import generate  # noqa: E402
from foresight.netsim.learned import LearnedAttacker, PolicyNet, episode_reward, ppo_update  # noqa: E402
from foresight.netsim.live_defense import model_scorer, run_live  # noqa: E402


def fit(df: pd.DataFrame, seed: int = 0):
    df = df[df.groupby("decision")["hit"].transform("first")]
    clf = LGBMClassifier(n_estimators=300, learning_rate=0.05, num_leaves=31, min_child_samples=50,
                         subsample=0.8, subsample_freq=1, colsample_bytree=0.8, random_state=seed, verbose=-1,
                         n_jobs=1)  # one thread: runs go in parallel and predict per step
    return clf.fit(df[FEATURES], df["label"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--defender", choices=["fixed", "retraining"], default="fixed")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--stages", type=float, nargs="+", default=[0.0, 0.1, 0.25, 0.5])
    ap.add_argument("--stage-episodes", type=int, default=1536)
    ap.add_argument("--k", type=int, default=3)
    ap.add_argument("--observe", type=float, default=0.5)
    ap.add_argument("--p-final", type=float, default=0.5)
    ap.add_argument("--test-nets", type=int, default=15)
    ap.add_argument("--runs", type=int, default=8)
    ap.add_argument("--eps", type=int, default=24)
    ap.add_argument("--threads", type=int, default=1)
    ap.add_argument("--out", default="results/netsim")
    ap.add_argument("--tag", default="")
    args = ap.parse_args()
    torch.set_num_threads(args.threads)
    torch.manual_seed(args.seed)
    rng = np.random.default_rng(args.seed)
    t0 = time.time()
    fnets = [generate(seed=100 + s) for s in range(40)]
    scripted = record(fnets, [PlannerAttacker, GreedyAttacker], 10, seed=0, observe=args.observe)
    clf = fit(scripted)
    train = [generate(seed=i) for i in range(40)]
    test = [generate(seed=5000 + i) for i in range(args.test_nets)]
    pol = PolicyNet()
    opt = torch.optim.Adam(pol.parameters(), lr=3e-3)

    def score_now(stage, episodes):
        sc = model_scorer(clf)
        outs = []
        for k, net in enumerate(test):
            for r in range(args.runs):
                s = 7_000 + args.seed + 100 * k + r
                outs.append(run_live(net, LearnedAttacker(pol, seed=s), sc, k=args.k, p_trigger=args.p_final,
                                     observe=args.observe, seed=s))
        row = {"defender": args.defender, "seed": args.seed, "stage_p_trigger": stage, "episodes": episodes,
               "caught": float(np.mean([o.caught_by_tripwire for o in outs])),
               "attacker_won": float(np.mean([o.won for o in outs]))}
        print(row, f"{time.time()-t0:.0f}s", flush=True)
        return row

    rows = [score_now(None, 0)]
    done = 0
    for p in args.stages:
        sc = model_scorer(clf)
        for _ in range(args.stage_episodes // args.eps):
            batch = []
            for _ in range(args.eps):
                s = int(rng.integers(1 << 31))
                a = LearnedAttacker(pol, seed=s)
                o = run_live(train[int(rng.integers(len(train)))], a, sc, k=args.k, p_trigger=p,
                             observe=args.observe, seed=s)
                batch.append((a.trace, episode_reward(o)))
            ppo_update(pol, opt, batch)
            done += args.eps
        if args.defender == "retraining":
            snap = copy.deepcopy(pol)
            seen = record(fnets, [lambda seed: LearnedAttacker(snap, seed=seed)], 10,
                          seed=int(rng.integers(1 << 31)), observe=args.observe)
            seen["decision"] += scripted["decision"].max() + 1
            clf = fit(pd.concat([scripted, seen], ignore_index=True))
        rows.append(score_now(p, done))
    out = Path(args.out)
    pd.DataFrame(rows).to_csv(out / f"live_curriculum{args.tag}_{args.defender}_s{args.seed}.csv", index=False)


if __name__ == "__main__":
    main()
