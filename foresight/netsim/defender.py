"""Decoy placement strategies and their evaluation.

A decoy is either a honey credential (cached on a host, claiming admin rights on
a valuable target) or a honey host (a clone of a real host in some zone). The
defender has a budget of decoys and does not know where the attacker enters.

Strategies:
  random       uniform over candidate decoys
  busiest      honey credentials on the hosts with the most cached sessions
  predicted    simulate the attacker population on the undefended network,
               forecast which hosts attackers will act on next, and plant
               honey credentials there (Foresight's live horizon)
  stackelberg  greedy best response: add, one at a time, the candidate decoy
               that most raises the simulated catch rate against the population
"""
from __future__ import annotations

import copy
from collections import Counter
from dataclasses import dataclass

import numpy as np

from .attackers import GreedyAttacker, PlannerAttacker, RandomAttacker
from .env import AttackEnv
from .model import Network

DEFAULT_POPULATION = (PlannerAttacker, GreedyAttacker)


@dataclass(frozen=True)
class Decoy:
    kind: str        # "cred" | "host"
    host: int        # cred: where it is cached; host: template host to clone
    target: int = -1  # cred: host it claims admin on


def apply(net: Network, decoys: list[Decoy]) -> Network:
    n = copy.deepcopy(net)
    for d in decoys:
        if d.kind == "cred":
            n.add_decoy_credential(d.host, {d.target})
        else:
            n.add_decoy_host(n.hosts[d.host].zone, d.host)
    return n


def candidates(net: Network) -> list[Decoy]:
    dc = [h.id for h in net.hosts if h.zone == "dc" and not h.decoy]
    jewels = net.crown_jewels
    target = dc[0] if dc else jewels[0]
    out = [Decoy("cred", h.id, target) for h in net.hosts if h.zone in ("workstation", "dmz", "server") and not h.decoy]
    out += [Decoy("host", h.id) for h in net.hosts if h.zone in ("server", "workstation") and not h.decoy][:20]
    return out


def evaluate(net: Network, decoys: list[Decoy], population=DEFAULT_POPULATION, runs: int = 30, seed: int = 0,
             max_steps: int = 60) -> dict[str, float]:
    """Catch and attacker-win rates over attackers x entry points x random seeds."""
    n = apply(net, decoys)
    caught = won = total = 0
    rng = np.random.default_rng(seed)
    for r in range(runs):
        for cls in population:
            s = int(rng.integers(1 << 31))
            env = AttackEnv(n, max_steps=max_steps, seed=s)
            out = env.run(cls(seed=s))
            caught += out.caught_by_decoy
            won += out.won
            total += 1
    return {"caught": caught / total, "attacker_won": won / total}


def place_random(net: Network, budget: int, seed: int = 0, **_) -> list[Decoy]:
    c = candidates(net)
    idx = np.random.default_rng(seed).choice(len(c), size=min(budget, len(c)), replace=False)
    return [c[i] for i in idx]


def place_busiest(net: Network, budget: int, **_) -> list[Decoy]:
    c = [d for d in candidates(net) if d.kind == "cred"]
    c.sort(key=lambda d: -len(net.sessions.get(d.host, ())))
    return c[:budget]


def predicted_moves(net: Network, population=DEFAULT_POPULATION, runs: int = 40, seed: int = 0) -> Counter:
    """How often simulated attackers act on each host (the next-move forecast)."""
    rng = np.random.default_rng(seed)
    visits: Counter = Counter()
    for _ in range(runs):
        for cls in population:
            s = int(rng.integers(1 << 31))
            out = AttackEnv(net, seed=s).run(cls(seed=s))
            for a in out.path:
                visits[a.host] += 1
    return visits


def place_predicted(net: Network, budget: int, seed: int = 0, population=DEFAULT_POPULATION, **_) -> list[Decoy]:
    visits = predicted_moves(net, population, seed=seed)
    cand = {d.host: d for d in candidates(net) if d.kind == "cred"}
    ranked = [h for h, _ in visits.most_common() if h in cand]
    return [cand[h] for h in ranked[:budget]]


def place_stackelberg(net: Network, budget: int, seed: int = 0, population=DEFAULT_POPULATION,
                      runs: int = 8, shortlist: int = 25, **_) -> list[Decoy]:
    """Greedy best response against the attacker population (simulation-in-the-loop)."""
    visits = predicted_moves(net, population, seed=seed)
    pool = candidates(net)
    # shortlist by predicted activity so search stays cheap
    pool.sort(key=lambda d: -visits.get(d.host, 0))
    pool = pool[:shortlist]
    chosen: list[Decoy] = []
    for _ in range(budget):
        best, best_v = None, -1.0
        for d in pool:
            if d in chosen:
                continue
            v = evaluate(net, chosen + [d], population, runs=runs, seed=seed + 7)["caught"]
            if v > best_v:
                best, best_v = d, v
        if best is None:
            break
        chosen.append(best)
    return chosen


STRATEGIES = {
    "random": place_random,
    "busiest": place_busiest,
    "predicted": place_predicted,
    "stackelberg": place_stackelberg,
}
