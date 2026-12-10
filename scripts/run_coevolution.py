"""Co-evolution: a learning attacker and a learning defender trained in turns.

Each generation: (1) the attacker trains with PPO against placements sampled
from the current defender policy, (2) the defender trains with REINFORCE on
catch rate against the current attacker plus the scripted attackers.
Held-out evaluation after every generation compares the learned defender with
Stackelberg placement (planned against scripted attackers) and random.
"""
from __future__ import annotations

import argparse
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from foresight.netsim.attackers import GreedyAttacker, PlannerAttacker  # noqa: E402
from foresight.netsim.defender import REALISTIC, apply, place_random, place_stackelberg, predicted_moves  # noqa: E402
from foresight.netsim.env import AttackEnv  # noqa: E402
from foresight.netsim.generator import generate  # noqa: E402
from foresight.netsim.learned import LearnedAttacker, PolicyNet, episode_reward, ppo_update  # noqa: E402
from foresight.netsim.learned_defender import DefenderNet, sample_placement  # noqa: E402


def episodes(net, attackers, n, rng):
    caught = won = 0
    for _ in range(n):
        for make in attackers:
            s = int(rng.integers(1 << 31))
            out = AttackEnv(net, seed=s).run(make(s))
            caught += out.caught_by_decoy
            won += out.won
    k = n * len(attackers)
    return caught / k, won / k


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--generations", type=int, default=4)
    ap.add_argument("--train-nets", type=int, default=40)
    ap.add_argument("--test-nets", type=int, default=15)
    ap.add_argument("--budget", type=int, default=3)
    ap.add_argument("--att-iters", type=int, default=40)
    ap.add_argument("--def-iters", type=int, default=40)
    ap.add_argument("--eps", type=int, default=24)
    ap.add_argument("--runs", type=int, default=10)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--realistic", action="store_true")
    ap.add_argument("--out", default="results/netsim")
    ap.add_argument("--fictitious", action="store_true",
                    help="train each side against a pool of all past opponents, not just the latest")
    ap.add_argument("--threads", type=int, default=4)
    args = ap.parse_args()
    REALISTIC["on"] = args.realistic
    torch.manual_seed(args.seed)
    torch.set_num_threads(args.threads)
    rng = np.random.default_rng(args.seed)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    train = [generate(seed=i) for i in range(args.train_nets)]
    test = [generate(seed=5000 + i) for i in range(args.test_nets)]
    scripted = (PlannerAttacker, GreedyAttacker)
    visits_train = [predicted_moves(n, scripted, runs=10, seed=i) for i, n in enumerate(train)]
    visits_test = [predicted_moves(n, scripted, runs=10, seed=i) for i, n in enumerate(test)]
    stack_test = [place_stackelberg(n, args.budget, seed=i, runs=4) for i, n in enumerate(test)]
    rand_test = [place_random(n, args.budget, seed=i) for i, n in enumerate(test)]
    att, dfn = PolicyNet(), DefenderNet()
    att_opt = torch.optim.Adam(att.parameters(), lr=3e-3)
    def_opt = torch.optim.Adam(dfn.parameters(), lr=1e-2)
    rows = []
    att_pool: list[PolicyNet] = []
    def_pool: list[DefenderNet] = []
    for gen in range(args.generations):
        t0 = time.time()
        # (1) attacker vs current defender's sampled placements (plus some undefended networks)
        for it in range(args.att_iters):
            batch = []
            for _ in range(args.eps):
                k = int(rng.integers(len(train)))
                opp = dfn
                if args.fictitious and def_pool and rng.random() < 0.5:
                    opp = def_pool[int(rng.integers(len(def_pool)))]
                with torch.no_grad():
                    dec, _ = sample_placement(opp, train[k], args.budget, visits_train[k], rng)
                net = apply(train[k], dec) if rng.random() < 0.8 else train[k]
                s = int(rng.integers(1 << 31))
                a = LearnedAttacker(att, seed=s)
                o = AttackEnv(net, seed=s).run(a)
                batch.append((a.trace, episode_reward(o)))
            ppo_update(att, att_opt, batch)
        snap = PolicyNet()
        snap.load_state_dict(att.state_dict())
        learned = lambda s, p=snap: LearnedAttacker(p, seed=s)  # noqa: E731
        population = [learned, learned, lambda s: PlannerAttacker(seed=s), lambda s: GreedyAttacker(seed=s)]
        if args.fictitious:
            population += [lambda s, p=old: LearnedAttacker(p, seed=s) for old in att_pool]
            att_pool.append(snap)
        # (2) defender vs current attacker (REINFORCE with a running baseline)
        base = 0.0
        for it in range(args.def_iters):
            def_opt.zero_grad()
            loss = torch.zeros(())
            rewards = []
            for _ in range(8):
                k = int(rng.integers(len(train)))
                dec, logp = sample_placement(dfn, train[k], args.budget, visits_train[k], rng)
                c, _w = episodes(apply(train[k], dec), population, 2, rng)
                rewards.append(c)
                loss = loss - (c - base) * logp
            (loss / 8).backward()
            def_opt.step()
            base = 0.9 * base + 0.1 * float(np.mean(rewards))
        if args.fictitious:
            dsnap = DefenderNet()
            dsnap.load_state_dict(dfn.state_dict())
            def_pool.append(dsnap)
        # held-out evaluation
        ev_rng = np.random.default_rng(99_000 + gen)
        for dname in ["learned", "stackelberg", "random", "none"]:
            for aname, make in [("learned", learned), ("planner", lambda s: PlannerAttacker(seed=s)),
                                ("greedy", lambda s: GreedyAttacker(seed=s))]:
                cs, ws = [], []
                for k, n in enumerate(test):
                    if dname == "learned":
                        with torch.no_grad():
                            dec, _ = sample_placement(dfn, n, args.budget, visits_test[k], ev_rng)
                    else:
                        dec = {"stackelberg": stack_test[k], "random": rand_test[k], "none": []}[dname]
                    c, w = episodes(apply(n, dec), [make], args.runs, ev_rng)
                    cs.append(c)
                    ws.append(w)
                rows.append({"generation": gen, "defender": dname, "attacker": aname,
                             "caught": np.mean(cs), "attacker_won": np.mean(ws)})
        df = pd.DataFrame(rows)
        print(f"generation {gen} ({time.time() - t0:.0f}s)", flush=True)
        print(df[df.generation == gen].to_string(index=False), flush=True)
    tag = ("_realistic" if args.realistic else "") + ("_fictitious" if args.fictitious else "")
    df.to_csv(out / f"coevolution{tag}.csv", index=False)
    torch.save({"attacker": att.state_dict(), "defender": dfn.state_dict()}, out / f"coevolution{tag}.pt")
    piv = df[df.generation == df.generation.max()].pivot_table(index="defender", columns="attacker",
                                                                values="caught")
    lines = ["# Co-evolution: learning attacker vs learning defender", "",
             f"{args.generations} generations, budget {args.budget}, "
             f"{'realistic' if args.realistic else 'basic'} decoys, {args.test_nets} held-out networks.", "",
             "## Catch rate in the final generation (rows: defender, columns: attacker)", "",
             piv.to_markdown(floatfmt=".3f"), "", "## All generations", "",
             df.to_markdown(index=False, floatfmt=".3f"), ""]
    (out / f"coevolution{tag}_summary.md").write_text("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
