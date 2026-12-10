"""A learning defender: a randomized decoy-placement policy.

For each candidate decoy the policy computes a score from features the
defender knows about its own network (zone, crown-jewel adjacency, how many
cached sessions sit on the holder, how often simulated attackers act there, the
decoy type and its target). It samples `budget` decoys without replacement from
the softmax, so placements are a mixed strategy: an attacker cannot memorize
one layout. Trained with REINFORCE on catch rate against the current attacker.
"""
from __future__ import annotations

from collections import Counter

import numpy as np
import torch
from torch import nn

from .defender import Decoy, candidates
from .model import Network

N_DFEAT = 12


def decoy_features(net: Network, cands: list[Decoy], visits: Counter) -> np.ndarray:
    tot = max(sum(visits.values()), 1)
    jewels = set(net.crown_jewels)
    f = np.zeros((len(cands), N_DFEAT), dtype=np.float32)
    for i, d in enumerate(cands):
        h = net.hosts[d.host]
        f[i, 0] = float(d.kind == "cred")
        f[i, 1 + {"dmz": 0, "workstation": 1, "server": 2, "dc": 3}.get(h.zone, 1)] = 1.0
        f[i, 5] = len(net.sessions.get(d.host, ())) / 5.0
        f[i, 6] = visits.get(d.host, 0) / tot * 10
        f[i, 7] = float(d.host in jewels)
        f[i, 8] = float(d.target in jewels)
        f[i, 9] = float(d.target >= 0 and net.hosts[d.target].zone == "dc")
        f[i, 10] = float(d.host in net.entry_hosts)
        f[i, 11] = max((s.exploit_p for s in h.services), default=0.0)
    return f


class DefenderNet(nn.Module):
    def __init__(self, hidden: int = 32):
        super().__init__()
        self.score = nn.Sequential(nn.Linear(N_DFEAT, hidden), nn.Tanh(), nn.Linear(hidden, 1))

    def forward(self, f: torch.Tensor) -> torch.Tensor:
        return self.score(f).squeeze(-1)


def sample_placement(policy: DefenderNet, net: Network, budget: int, visits: Counter, rng,
                     greedy: bool = False) -> tuple[list[Decoy], torch.Tensor]:
    """Sample decoys without replacement; returns placement and its log-probability (with grad)."""
    cands = candidates(net)
    logits = policy(torch.from_numpy(decoy_features(net, cands, visits)))
    mask = torch.zeros(len(cands), dtype=torch.bool)
    logp = torch.zeros(())
    chosen = []
    for _ in range(min(budget, len(cands))):
        lg = logits.masked_fill(mask.clone(), -1e9)
        probs = torch.softmax(lg, 0)
        if greedy:
            i = int(torch.argmax(probs))
        else:
            p = probs.detach().numpy().astype(np.float64)
            i = int(rng.choice(len(cands), p=p / p.sum()))
        logp = logp + torch.log(probs[i] + 1e-12)
        mask[i] = True
        chosen.append(cands[i])
    return chosen, logp
