"""Next-move forecaster: given an intrusion in progress, rank the attacker's next action.

Training data are simulated intrusions: at every decision we record each legal
action's features and which one the attacker took. A gradient-boosted model
scores candidates; the forecast is the ranking over legal actions, and a
host-level forecast (which machine is touched next) takes each host's best
candidate. That host forecast is what a defender needs to place a decoy or
raise monitoring one step ahead.

Assumption (v1): the defender sees the attacker's actions and can infer the
attacker's state (owned hosts, harvested credentials) from them. Real telemetry
is partial; this is the upper bound on what a next-move model can do here.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .env import Action, AttackEnv, State
from .learned import N_FEAT, action_features
from .model import Network

HISTORY_FEATURES = [
    "same_host_as_last", "attempts_on_host", "retry_same_action", "newly_reachable",
    "host_just_owned", "same_zone_as_last", "owned_share",
    "last_dump", "last_exploit", "last_login",
]
FEATURES = [f"a{i}" for i in range(N_FEAT)] + HISTORY_FEATURES


def history_features(env: AttackEnv, s: State, acts: list[Action]) -> np.ndarray:
    net = env.net
    out = np.zeros((len(acts), len(HISTORY_FEATURES)), dtype=np.float32)
    last = s.path[-1] if s.path else None
    attempts: dict[int, int] = {}
    tried: set[tuple] = set()
    for a in s.path:
        attempts[a.host] = attempts.get(a.host, 0) + 1
        tried.add((a.kind, a.host, a.arg))
    just_owned = last is not None and last.kind != "dump" and last.host in s.owned
    for i, a in enumerate(acts):
        f = out[i]
        if last is not None:
            f[0] = float(a.host == last.host)
            f[5] = float(net.hosts[a.host].zone == net.hosts[last.host].zone)
            f[7 + {"dump": 0, "exploit": 1, "login": 2}[last.kind]] = 1.0
            if just_owned and a.host != last.host:
                f[3] = float(net.can_reach(last.host, a.host))
        f[1] = min(attempts.get(a.host, 0), 5) / 5.0
        f[2] = float((a.kind, a.host, a.arg) in tried)
        f[4] = float(just_owned and a.host == last.host)
        f[6] = len(s.owned) / len(net.hosts)
    return out


def candidate_features(env: AttackEnv, s: State, acts: list[Action]) -> np.ndarray:
    return np.hstack([action_features(env, s, acts), history_features(env, s, acts)])


@dataclass
class Recorder:
    """Wraps an attacker policy and records every decision it makes."""

    inner: object
    decisions: list[tuple[np.ndarray, list[int], int]] = field(default_factory=list)

    def act(self, env: AttackEnv, s: State, acts: list[Action]) -> Action:
        a = self.inner.act(env, s, acts)
        if len(acts) > 1:  # a forced move says nothing about the forecaster
            self.decisions.append((candidate_features(env, s, acts), [x.host for x in acts], acts.index(a)))
        return a


def record(nets: list[Network], attackers: list, episodes: int, seed: int = 0) -> pd.DataFrame:
    """One row per (decision, legal action): features, host, label (taken?)."""
    rng = np.random.default_rng(seed)
    frames, dec_id = [], 0
    for ni, net in enumerate(nets):
        for make in attackers:
            for _ in range(episodes):
                s = int(rng.integers(1 << 31))
                rec = Recorder(make(s))
                AttackEnv(net, seed=s).run(rec)
                for feats, hosts, chosen in rec.decisions:
                    df = pd.DataFrame(feats, columns=FEATURES)
                    df["host"] = hosts
                    df["label"] = 0
                    df.loc[chosen, "label"] = 1
                    df["decision"] = dec_id
                    df["net"] = ni
                    df["attacker"] = getattr(rec.inner, "name", type(rec.inner).__name__)
                    frames.append(df)
                    dec_id += 1
    return pd.concat(frames, ignore_index=True)


def topk_accuracy(df: pd.DataFrame, score_col: str, k: int, level: str = "action", seed: int = 0) -> float:
    """Share of decisions where the taken action (or its host) is in the top k.

    Ties are broken at random. At host level, each host is scored by its best
    candidate action and the question is whether the next host touched is in the top k.
    """
    rng = np.random.default_rng(seed)
    d = df.assign(_u=rng.random(len(df)))
    if level == "host":
        d = (d.groupby(["decision", "host"], as_index=False)
             .agg(**{score_col: (score_col, "max"), "label": ("label", "max"), "_u": ("_u", "max")}))
    d = d.sort_values(["decision", score_col, "_u"], ascending=[True, False, False])
    d["_rank"] = d.groupby("decision").cumcount()
    return float(d.loc[d["label"] == 1, "_rank"].lt(k).groupby(d["decision"]).any().mean())
