"""A learning attacker: policy gradient over per-action features.

The policy scores every legal action with a small MLP over features an attacker
can observe (action type, target zone and value, exploit odds, noise, and for
credentials: how many hosts the account is admin on, how many machines it has
sessions on, whether it claims domain-controller rights). Softmax over scores
gives the action distribution, so the policy handles any network size.

Trained with PPO against networks defended by decoys, it can learn what a human
red-teamer learns: honey credentials look too good (one cached session,
admin on exactly the DC) and real admin credentials look lived-in.
"""
from __future__ import annotations

import numpy as np
import torch
from torch import nn

from .env import Action, AttackEnv, State

N_FEAT = 18


def action_features(env: AttackEnv, s: State, acts: list[Action]) -> np.ndarray:
    net = env.net
    session_count: dict[int, int] = {}
    for h, accs in net.sessions.items():
        for a in accs:
            session_count[a] = session_count.get(a, 0) + 1
    dcs = {h.id for h in net.hosts if h.zone == "dc"}
    out = np.zeros((len(acts), N_FEAT), dtype=np.float32)
    for i, a in enumerate(acts):
        h = net.hosts[a.host]
        f = out[i]
        f[{"dump": 0, "exploit": 1, "login": 2}[a.kind]] = 1.0
        f[3 + {"dmz": 0, "workstation": 1, "server": 2, "dc": 3}.get(h.zone, 1)] = 1.0
        f[7] = float(h.value > 0 or h.zone == "dc")
        f[8] = len(net.sessions.get(a.host, ())) / 5.0
        if a.kind == "exploit":
            svc = h.services[a.arg]
            f[9], f[10] = svc.exploit_p, svc.noise
        if a.kind == "login":
            acc = net.accounts[a.arg]
            admin = net.admin_hosts(a.arg)
            f[11] = min(len(admin), 50) / 50.0
            f[12] = float(acc.domain_admin)
            f[13] = min(session_count.get(a.arg, 0), 10) / 10.0
            f[14] = float(bool(admin & dcs) and not acc.domain_admin)
            f[15] = float(session_count.get(a.arg, 0) <= 1)
        f[16] = s.steps / env.max_steps
        f[17] = len(s.creds) / 20.0
    return out


class PolicyNet(nn.Module):
    def __init__(self, hidden: int = 64):
        super().__init__()
        self.score = nn.Sequential(nn.Linear(N_FEAT, hidden), nn.Tanh(), nn.Linear(hidden, hidden), nn.Tanh(),
                                   nn.Linear(hidden, 1))
        self.value = nn.Sequential(nn.Linear(N_FEAT, hidden), nn.Tanh(), nn.Linear(hidden, 1))

    def forward(self, feats: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        logits = self.score(feats).squeeze(-1)
        v = self.value(feats.mean(0, keepdim=True)).squeeze()
        return logits, v


class LearnedAttacker:
    name = "learned"

    def __init__(self, net: PolicyNet | None = None, seed: int = 0, greedy: bool = False):
        self.net = net or PolicyNet()
        self.rng = np.random.default_rng(seed)
        self.greedy = greedy
        self.trace: list[tuple[np.ndarray, int, float, float]] = []  # feats, choice, logp, value

    @torch.no_grad()
    def act(self, env: AttackEnv, s: State, acts: list[Action]) -> Action:
        feats = action_features(env, s, acts)
        logits, v = self.net(torch.from_numpy(feats))
        probs = torch.softmax(logits, 0).numpy().astype(np.float64)
        probs /= probs.sum()
        i = int(probs.argmax()) if self.greedy else int(self.rng.choice(len(acts), p=probs))
        self.trace.append((feats, i, float(np.log(probs[i] + 1e-12)), float(v)))
        return acts[i]


def episode_reward(out) -> float:
    if out.won:
        return 1.0 - 0.005 * out.steps
    if out.detected:
        return -1.0
    return -0.2


def ppo_update(policy: PolicyNet, opt, batch, clip: float = 0.2, epochs: int = 4, ent_coef: float = 0.01,
               gamma: float = 0.99) -> float:
    """batch: list of (trace, final_reward). Sparse terminal reward, discounted to each step."""
    steps = []
    for trace, r in batch:
        T = len(trace)
        for t, (feats, i, logp, v) in enumerate(trace):
            ret = r * gamma ** (T - 1 - t)
            steps.append((feats, i, logp, v, ret))
    if not steps:
        return 0.0
    adv = np.array([ret - v for *_, v, ret in steps], dtype=np.float32)
    adv = (adv - adv.mean()) / (adv.std() + 1e-6)
    total = 0.0
    for _ in range(epochs):
        opt.zero_grad()
        loss = torch.zeros(())
        for (feats, i, old_logp, _v, ret), a in zip(steps, adv):
            logits, v = policy(torch.from_numpy(feats))
            logp_all = torch.log_softmax(logits, 0)
            ratio = torch.exp(logp_all[i] - old_logp)
            pg = -torch.min(ratio * a, torch.clamp(ratio, 1 - clip, 1 + clip) * a)
            ent = -(logp_all.exp() * logp_all).sum()
            loss = loss + pg + 0.5 * (v - ret) ** 2 - ent_coef * ent
        loss = loss / len(steps)
        loss.backward()
        nn.utils.clip_grad_norm_(policy.parameters(), 0.5)
        opt.step()
        total = float(loss.detach())
    return total
