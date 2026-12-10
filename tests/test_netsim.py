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


def test_stackelberg_beats_random_placement():
    from foresight.netsim.defender import evaluate, place_random, place_stackelberg
    s_c = r_c = 0.0
    for i in range(3):
        net = generate(seed=500 + i)
        s_c += evaluate(net, place_stackelberg(net, 2, seed=i, runs=4), runs=10, seed=99 + i)["caught"]
        r_c += evaluate(net, place_random(net, 2, seed=i), runs=10, seed=99 + i)["caught"]
    assert s_c > r_c


def test_decoys_do_not_mutate_original_network():
    from foresight.netsim.defender import Decoy, apply
    net = generate(seed=1)
    n_hosts, n_acc = len(net.hosts), len(net.accounts)
    apply(net, [Decoy("cred", net.entry_hosts[0], 0), Decoy("host", 5)])
    assert len(net.hosts) == n_hosts and len(net.accounts) == n_acc


def test_learned_attacker_features_flag_lonely_dc_credentials():
    from foresight.netsim.defender import Decoy, apply
    from foresight.netsim.env import Action, AttackEnv
    from foresight.netsim.learned import action_features
    net = generate(seed=2)
    dc = next(h.id for h in net.hosts if h.zone == "dc")
    e = net.entry_hosts[0]
    dnet = apply(net, [Decoy("cred", e, dc)])
    env = AttackEnv(dnet)
    s = env.reset(e)
    decoy_id = len(dnet.accounts) - 1
    s.creds.add(decoy_id)
    f = action_features(env, s, [Action("login", dc, decoy_id)])[0]
    assert f[14] == 1.0 and f[15] == 1.0   # claims DC rights without being DA; one cached session


def test_realistic_decoys_remove_tells():
    from foresight.netsim.defender import Decoy, apply
    net = generate(seed=4)
    srv = next(h.id for h in net.hosts if h.zone == "server" and net.sessions[h.id])
    ws = net.entry_hosts[0]
    d = apply(net, [Decoy("cred", ws, srv), Decoy("host", srv)], realistic=True)
    cred = next(a for a in d.accounts if a.decoy and a.name.startswith("svc-backup"))
    holders = [h for h, accs in d.sessions.items() if cred.id in accs]
    assert len(holders) == 3 and len(cred.admin_on) > 1
    honey = d.hosts[-1]
    assert honey.decoy and [s.exploit_p for s in honey.services] == [s.exploit_p for s in net.hosts[srv].services]
    assert len(d.sessions[honey.id]) == len(net.sessions[srv])


def test_defender_policy_samples_distinct_decoys_and_learns_preference():
    from collections import Counter

    import torch

    from foresight.netsim.learned_defender import DefenderNet, sample_placement
    net = generate(seed=6)
    rng = np.random.default_rng(0)
    pol = DefenderNet()
    dec, logp = sample_placement(pol, net, 3, Counter(), rng)
    assert len(set(dec)) == 3 and logp.requires_grad
    # reward honey credentials only: the policy should shift toward them
    opt = torch.optim.Adam(pol.parameters(), lr=0.05)
    for _ in range(60):
        dec, logp = sample_placement(pol, net, 3, Counter(), rng)
        r = sum(d.kind == "cred" for d in dec) / 3
        opt.zero_grad()
        (-(r - 0.5) * logp).backward()
        opt.step()
    dec, _ = sample_placement(pol, net, 3, Counter(), rng, greedy=True)
    assert all(d.kind == "cred" for d in dec)
