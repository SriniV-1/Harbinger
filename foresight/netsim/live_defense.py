"""Live defense: move tripwires one step ahead of an intrusion in progress.

Static decoys are placed before the attack and an attacker can learn to avoid
them (see the self-play results). Here the defender re-arms `k` tripwires after
every action it observes, on the hosts the next-move forecaster ranks highest.
If the attacker's next action touches an armed host, the tripwire fires with
probability `p_trigger` (a tripwire is a honey token or focused monitoring on
that host; real ones miss sometimes). The defender only sees a share
`observe` of the attacker's actions and forecasts from the state it can infer.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import numpy as np
import pandas as pd

from .env import AttackEnv
from .forecaster import FEATURES, Recorder, candidate_features, history_features
from .model import Network

# scorer(env, view_state, candidate_actions, feats, rng) -> one score per candidate
Scorer = Callable[..., np.ndarray]


def model_scorer(clf) -> Scorer:
    def score(env, view, cand, feats, rng):
        return clf.predict_proba(pd.DataFrame(feats, columns=FEATURES))[:, 1]
    return score


def last_host_scorer(env, view, cand, feats, rng):
    h = history_features(env, view, cand)
    return h[:, 0] + h[:, 4] + 0.5 * h[:, 3] + rng.random(len(cand)) * 1e-6


def random_scorer(env, view, cand, feats, rng):
    return rng.random(len(cand))


@dataclass
class LiveResult:
    caught_by_tripwire: bool
    won: bool
    detected: bool
    steps: int


def armed_hosts(env: AttackEnv, rec: Recorder, scorer: Scorer, k: int, rng) -> set[int]:
    view = rec.view
    cand = env.actions(view)
    if not cand:
        return set()
    feats = candidate_features(env, view, cand)
    scores = scorer(env, view, cand, feats, rng)
    best: dict[int, float] = {}
    for a, sc in zip(cand, scores):
        best[a.host] = max(best.get(a.host, -np.inf), float(sc))
    return {h for h, _ in sorted(best.items(), key=lambda x: -x[1])[:k]}


def run_live(net: Network, attacker, scorer: Scorer, k: int = 1, p_trigger: float = 0.5,
             observe: float = 1.0, seed: int = 0, max_steps: int = 60) -> LiveResult:
    env = AttackEnv(net, max_steps=max_steps, seed=seed)
    rng = np.random.default_rng(seed + 17)
    rec = Recorder(attacker, observe=observe, seed=seed + 1, keep=False)
    s = env.reset()
    rec._update_view(env, s)
    armed = armed_hosts(env, rec, scorer, k, rng)
    while not (s.won or s.detected) and s.steps < max_steps:
        acts = env.actions(s)
        if not acts:
            break
        a = rec.act(env, s, acts)
        if a.host in armed and rng.random() < p_trigger:
            return LiveResult(True, False, True, s.steps + 1)
        s, caught = env.step(s, a)
        if caught:  # a static decoy, if any were placed
            return LiveResult(False, False, True, s.steps)
        rec._update_view(env, s)
        armed = armed_hosts(env, rec, scorer, k, rng)
    return LiveResult(False, s.won, s.detected, s.steps)
