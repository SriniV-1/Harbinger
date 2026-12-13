"""Next-move forecaster: given an intrusion in progress, rank the attacker's next action.

Training data are simulated intrusions: at every decision we record each legal
action's features and which one the attacker took. A gradient-boosted model
scores candidates; the forecast is the ranking over legal actions, and a
host-level forecast (which machine is touched next) takes each host's best
candidate. That host forecast is what a defender needs to place a decoy or
raise monitoring one step ahead.

Telemetry: each attacker action is seen by the defender with probability
`observe`. The forecaster only knows the state it can infer from what it saw
(the entry host, hosts where it saw successful activity, credentials from dumps
it saw) and ranks the actions legal from that inferred state. If the attacker's
true next action is not legal from the inferred state, the forecast is a miss.
With observe=1 the inferred state equals the true state.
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
    """Wraps an attacker policy and records every decision from the defender's view.

    Each decision: features of the actions legal from the defender's inferred
    state, their hosts, and the index of the attacker's true action (-1 if it
    is not among them).
    """

    inner: object
    observe: float = 1.0
    seed: int = 0
    keep: bool = True  # False: only track the defender's view (live defense needs no training rows)
    decisions: list[tuple[np.ndarray, list[int], int]] = field(default_factory=list)
    view: State | None = None
    pending: tuple[Action, bool] | None = None

    def __post_init__(self):
        self.rng = np.random.default_rng(self.seed)

    def _update_view(self, env: AttackEnv, s: State) -> None:
        if self.view is None:
            self.view = State(owned=set(s.owned))  # entry host: the initial alert
        if self.pending is None:
            return
        a, seen = self.pending
        self.pending = None
        v = self.view
        if not seen:
            return
        v.steps += 1
        v.path.append(a)
        if a.kind == "dump":
            v.dumped.add(a.host)
            v.creds |= env.net.sessions.get(a.host, set())
        elif a.host in s.owned:
            v.owned.add(a.host)

    def act(self, env: AttackEnv, s: State, acts: list[Action]) -> Action:
        self._update_view(env, s)
        a = self.inner.act(env, s, acts)
        cand = env.actions(self.view) if self.observe < 1 else acts
        if self.keep and len(acts) > 1 and cand:  # a forced move says nothing about the forecaster
            chosen = cand.index(a) if a in cand else -1
            self.decisions.append((candidate_features(env, self.view if self.observe < 1 else s, cand),
                                   [x.host for x in cand], chosen))
        self.pending = (a, bool(self.rng.random() < self.observe))
        return a


def record(nets: list[Network], attackers: list, episodes: int, seed: int = 0,
           observe: float = 1.0) -> pd.DataFrame:
    """One row per (decision, candidate action): features, host, label (taken?),
    and `hit` (False for decisions whose true action was not a candidate)."""
    rng = np.random.default_rng(seed)
    frames, dec_id, ep = [], 0, 0
    for ni, net in enumerate(nets):
        for make in attackers:
            for _ in range(episodes):
                s = int(rng.integers(1 << 31))
                rec = Recorder(make(s), observe=observe, seed=s + 1)
                AttackEnv(net, seed=s).run(rec)
                for feats, hosts, chosen in rec.decisions:
                    df = pd.DataFrame(feats, columns=FEATURES)
                    df["host"] = hosts
                    df["label"] = 0
                    if chosen >= 0:
                        df.loc[chosen, "label"] = 1
                    df["hit"] = chosen >= 0
                    df["decision"] = dec_id
                    df["episode"] = ep
                    df["net"] = ni
                    df["attacker"] = getattr(rec.inner, "name", type(rec.inner).__name__)
                    frames.append(df)
                    dec_id += 1
                ep += 1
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
    hit = d.loc[d["label"] == 1].groupby("decision")["_rank"].min().lt(k)
    # Decisions whose true action was not a candidate count as misses.
    return float(hit.reindex(d["decision"].unique(), fill_value=False).mean())


def bootstrap_topk(df: pd.DataFrame, score_col: str, k: int, level: str = "host",
                   n: int = 1000, seed: int = 0) -> tuple[float, float]:
    """95% interval for top-k accuracy, resampling whole intrusions (episodes)."""
    rng = np.random.default_rng(seed)
    d = df.assign(_u=np.random.default_rng(0).random(len(df)))
    if level == "host":
        d = (d.groupby(["episode", "decision", "host"], as_index=False)
             .agg(**{score_col: (score_col, "max"), "label": ("label", "max"), "_u": ("_u", "max")}))
    d = d.sort_values(["decision", score_col, "_u"], ascending=[True, False, False])
    d["_rank"] = d.groupby("decision").cumcount()
    per = d.groupby("decision").agg(ep=("episode", "first"),
                                    ok=("_rank", lambda r: bool((r[d.loc[r.index, "label"] == 1] < k).any())))
    by_ep = per.groupby("ep")["ok"].agg(["sum", "size"]).to_numpy(float)
    idx = rng.integers(0, len(by_ep), size=(n, len(by_ep)))
    acc = by_ep[idx, 0].sum(1) / by_ep[idx, 1].sum(1)
    lo, hi = np.percentile(acc, [2.5, 97.5])
    return float(lo), float(hi)


def train_forecaster(nets: list[Network], attackers: list, episodes: int, observe: float = 1.0, seed: int = 0):
    """Fit the next-move model on simulated intrusions seen at visibility `observe`."""
    from lightgbm import LGBMClassifier

    train = record(nets, attackers, episodes, seed=seed, observe=observe)
    train = train[train.groupby("decision")["hit"].transform("first")]
    clf = LGBMClassifier(n_estimators=300, learning_rate=0.05, num_leaves=31, min_child_samples=50,
                         subsample=0.8, subsample_freq=1, colsample_bytree=0.8, random_state=seed, verbose=-1)
    return clf.fit(train[FEATURES], train["label"])
