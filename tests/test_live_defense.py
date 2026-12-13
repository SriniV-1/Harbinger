import numpy as np

from foresight.netsim.attackers import GreedyAttacker, PlannerAttacker
from foresight.netsim.generator import generate
from foresight.netsim.live_defense import last_host_scorer, random_scorer, run_live


def _oracle(attacker_cls):
    """A scorer that knows the greedy rule exactly: an upper bound against the greedy attacker."""
    def score(env, view, cand, feats, rng):
        g = attacker_cls(seed=0)
        return np.array([g.score(env, a) for a in cand]) + rng.random(len(cand)) * 1e-3
    return score


def test_never_triggering_tripwire_changes_nothing():
    net = generate(seed=3)
    a = run_live(net, PlannerAttacker(seed=1), random_scorer, k=3, p_trigger=0.0, seed=1)
    assert not a.caught_by_tripwire


def test_better_forecasts_catch_more():
    nets = [generate(seed=100 + i) for i in range(4)]
    def rate(scorer):
        return np.mean([run_live(n, GreedyAttacker(seed=s), scorer, k=1, p_trigger=1.0, seed=s).caught_by_tripwire
                        for n in nets for s in range(5)])
    assert rate(_oracle(GreedyAttacker)) > rate(random_scorer)
    assert rate(_oracle(GreedyAttacker)) >= 0.9


def test_runs_with_partial_view():
    net = generate(seed=5)
    r = run_live(net, PlannerAttacker(seed=2), last_host_scorer, k=2, p_trigger=0.5, observe=0.3, seed=2)
    assert r.steps >= 1
