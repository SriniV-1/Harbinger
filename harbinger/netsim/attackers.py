"""Attacker policies.

RandomAttacker   picks uniformly among legal actions (floor).
GreedyAttacker   local heuristic: harvest credentials, prefer quiet admin logins,
                 then the likeliest exploit, biased toward high-value zones.
PlannerAttacker  BloodHound-style: knows the session/admin graph, runs Dijkstra
                 over hosts and accounts to the nearest crown jewel by expected
                 cost, takes the first step, replans every turn. This is the
                 attacker that decoy credentials are built to fool.
"""
from __future__ import annotations

import heapq
import math

import numpy as np

from .env import Action, AttackEnv, State

ZONE_PRIORITY = {"dc": 3.0, "server": 2.0, "dmz": 1.0, "workstation": 0.5}


class RandomAttacker:
    name = "random"

    def __init__(self, seed: int = 0):
        self.rng = np.random.default_rng(seed)

    def act(self, env: AttackEnv, s: State, acts: list[Action]) -> Action:
        return acts[int(self.rng.integers(len(acts)))]


class GreedyAttacker:
    name = "greedy"

    def __init__(self, seed: int = 0):
        self.rng = np.random.default_rng(seed)

    def score(self, env: AttackEnv, a: Action) -> float:
        h = env.net.hosts[a.host]
        zone = ZONE_PRIORITY.get(h.zone, 1.0) + (5.0 if h.value > 0 else 0.0)
        if a.kind == "dump":
            return 100.0
        if a.kind == "login":
            return 50.0 + zone
        svc = h.services[a.arg]
        return svc.exploit_p * 10 * zone - svc.noise * 5

    def act(self, env: AttackEnv, s: State, acts: list[Action]) -> Action:
        scores = np.array([self.score(env, a) for a in acts]) + self.rng.random(len(acts)) * 1e-3
        return acts[int(scores.argmax())]


class PlannerAttacker:
    """Shortest expected-cost path over (host, account) nodes to any crown jewel."""

    name = "planner"

    def __init__(self, seed: int = 0, exploit_weight: float = 1.0):
        self.rng = np.random.default_rng(seed)
        self.exploit_weight = exploit_weight
        self.fallback = GreedyAttacker(seed)

    def _plan(self, env: AttackEnv, s: State) -> list[tuple[str, int, int]]:
        net = env.net
        # node ids: ("h", host) / ("a", account); edge payload = action to take
        dist: dict[tuple[str, int], float] = {}
        prev: dict[tuple[str, int], tuple[tuple[str, int], tuple[str, int, int]]] = {}
        pq: list[tuple[float, tuple[str, int]]] = []
        for h in s.owned:
            dist[("h", h)] = 0.0
            pq.append((0.0, ("h", h)))
        for a in s.creds:
            dist[("a", a)] = 0.0
            pq.append((0.0, ("a", a)))
        heapq.heapify(pq)
        goals = set(net.crown_jewels)
        admin = {a.id: net.admin_hosts(a.id) for a in net.accounts}
        while pq:
            d, node = heapq.heappop(pq)
            if d > dist.get(node, math.inf):
                continue
            kind, x = node
            if kind == "h" and x in goals and x not in s.owned:
                path = []
                while node in prev:
                    node, step = prev[node]
                    path.append(step)
                return path[::-1]
            edges = []
            if kind == "h":
                if x not in s.dumped or x not in s.owned:
                    for acc in net.sessions.get(x, ()):
                        edges.append((("a", acc), 1.0, ("dump", x, -1)))
                for t in net.hosts:
                    if t.id == x or not net.can_reach(x, t.id):
                        continue
                    best = max(((svc.exploit_p, i) for i, svc in enumerate(t.services)), default=(0.0, -1))
                    if best[0] > 0:
                        edges.append((("h", t.id), self.exploit_weight / best[0], ("exploit", t.id, best[1])))
            else:
                for t in admin[x]:
                    edges.append((("h", t), 1.0, ("login", t, x)))
            for nxt, w, step in edges:
                nd = d + w
                if nd < dist.get(nxt, math.inf):
                    dist[nxt] = nd
                    prev[nxt] = (node, step)
                    heapq.heappush(pq, (nd, nxt))
        return []

    def act(self, env: AttackEnv, s: State, acts: list[Action]) -> Action:
        legal = set(acts)
        for kind, host, arg in self._plan(env, s):
            a = Action(kind, host, arg)
            if a in legal:
                return a
            if kind == "dump" and host in s.owned and Action("dump", host) in legal:
                return Action("dump", host)
            # first step not yet legal (needs another hop): fall through to heuristic
            break
        return self.fallback.act(env, s, acts)
