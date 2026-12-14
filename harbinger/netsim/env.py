"""Attack episode simulator.

The attacker starts with a foothold on an entry host and repeats actions:
  exploit(host, service)   try a vulnerable service on a reachable host
  dump(host)               read cached credentials on an owned host
  login(host, account)     use an owned credential where that account is admin
Each action can be noticed by normal monitoring (service noise); touching a
decoy host or using a decoy credential is always detected. The episode ends at
a crown jewel (attacker wins), on detection (defender wins), or at the step
budget.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .model import Network


@dataclass(frozen=True)
class Action:
    kind: str     # "exploit" | "dump" | "login"
    host: int
    arg: int = -1  # service index for exploit, account id for login


@dataclass
class State:
    owned: set[int]
    creds: set[int] = field(default_factory=set)
    dumped: set[int] = field(default_factory=set)
    steps: int = 0
    detected: bool = False
    won: bool = False
    path: list[Action] = field(default_factory=list)


@dataclass
class Outcome:
    won: bool
    detected: bool
    caught_by_decoy: bool
    steps: int
    reached: int | None
    path: list[Action]


class AttackEnv:
    def __init__(self, net: Network, max_steps: int = 60, base_detect: float = 1.0, seed: int = 0):
        self.net = net
        self.max_steps = max_steps
        self.base_detect = base_detect   # scales ordinary monitoring noise
        self.rng = np.random.default_rng(seed)

    def reset(self, entry: int | None = None) -> State:
        e = entry if entry is not None else int(self.rng.choice(self.net.entry_hosts))
        return State(owned={e})

    def actions(self, s: State) -> list[Action]:
        net, acts = self.net, []
        for h in s.owned:
            if h not in s.dumped:
                acts.append(Action("dump", h))
        targets = {t.id for t in net.hosts if t.id not in s.owned
                   and any(net.can_reach(o, t.id) for o in s.owned)}
        for t in sorted(targets):
            for i, svc in enumerate(net.hosts[t].services):
                acts.append(Action("exploit", t, i))
            for a in sorted(s.creds):
                if t in net.admin_hosts(a):
                    acts.append(Action("login", t, a))
        return acts

    def step(self, s: State, a: Action) -> tuple[State, bool]:
        """Apply `a` in place. Returns (state, caught_by_decoy)."""
        net = self.net
        s.steps += 1
        s.path.append(a)
        host = net.hosts[a.host]
        decoy_hit = host.decoy
        if a.kind == "dump":
            s.dumped.add(a.host)
            s.creds |= net.sessions.get(a.host, set())
            noise = 0.05
        elif a.kind == "exploit":
            svc = host.services[a.arg]
            noise = svc.noise
            if self.rng.random() < svc.exploit_p:
                s.owned.add(a.host)
        else:  # login
            acc = net.accounts[a.arg]
            decoy_hit = decoy_hit or acc.decoy
            noise = 0.03
            if a.host in net.admin_hosts(a.arg):
                s.owned.add(a.host)
        if decoy_hit:
            s.detected = True
            return s, True
        if self.rng.random() < noise * self.base_detect * 0.2:
            s.detected = True
        if any(net.hosts[h].value > 0 and not net.hosts[h].decoy for h in s.owned):
            s.won = True
        return s, False

    def run(self, policy, entry: int | None = None) -> Outcome:
        s = self.reset(entry)
        caught = False
        while not (s.won or s.detected) and s.steps < self.max_steps:
            acts = self.actions(s)
            if not acts:
                break
            a = policy.act(self, s, acts)
            s, caught = self.step(s, a)
        reached = next((h for h in s.owned if self.net.hosts[h].value > 0), None)
        return Outcome(s.won, s.detected, caught, s.steps, reached, s.path)
