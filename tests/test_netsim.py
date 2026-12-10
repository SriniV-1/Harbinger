import numpy as np

from foresight.netsim.attackers import GreedyAttacker, PlannerAttacker, RandomAttacker
from foresight.netsim.env import AttackEnv
from foresight.netsim.generator import generate


def win_rate(policy_cls, n=60, decoys=None):
    wins = caught = 0
    for i in range(n):
        net = generate(seed=i)
        if decoys:
            decoys(net)
        env = AttackEnv(net, seed=i)
        out = env.run(policy_cls(seed=i), entry=net.entry_hosts[0])
        wins += out.won
        caught += out.caught_by_decoy
    return wins / n, caught / n


def test_generator_is_reproducible():
    a, b = generate(seed=3), generate(seed=3)
    assert [h.name for h in a.hosts] == [h.name for h in b.hosts]
    assert a.sessions == b.sessions and len(a.crown_jewels) >= 3


def test_planner_beats_random():
    r, _ = win_rate(RandomAttacker)
    p, _ = win_rate(PlannerAttacker)
    assert p > r + 0.2


def test_decoy_credential_on_entry_catches_planner():
    def plant(net):
        e = net.entry_hosts[0]
        dc = next(h.id for h in net.hosts if h.zone == "dc")
        net.add_decoy_credential(e, {dc}, "svc-backup")  # looks like a one-hop path to the DC
    _, caught = win_rate(PlannerAttacker, decoys=plant)
    assert caught > 0.8
