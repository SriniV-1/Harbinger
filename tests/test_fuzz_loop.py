import numpy as np
import pytest

from harbinger.fuzz.loop import Allocator, Arm, posterior, run_loop, survival


def test_survival_and_posterior_fall_with_exposure():
    assert survival(0, 1, 1500) == 1.0
    assert survival(1500, 1, 1500) == pytest.approx(0.5)
    qs = [posterior(0.05, h, 1, 1500) for h in (0, 300, 3000, 30000)]
    assert qs[0] == pytest.approx(0.05)
    assert all(x > y for x, y in zip(qs, qs[1:]))


def test_allocator_prefers_high_prior_then_moves_on():
    arms = [Arm("hi", 0.10, reach=0.5), Arm("lo", 0.02, reach=0.5)]
    alloc = Allocator(arms, seed=1)
    first = [alloc.choose(60).name for _ in range(200)]
    assert first.count("hi") > 150
    alloc.update(arms[0], 20000, 0.5, False)  # hammered without a crash
    later = [alloc.choose(60).name for _ in range(200)]
    assert later.count("lo") > 150


def test_unreached_function_is_tried_rarely_not_never():
    arms = [Arm("reached", 0.03, reach=0.4), Arm("dark", 0.03, reach=0.0)]
    alloc = Allocator(arms, seed=2)
    picks = [alloc.choose(60).name for _ in range(500)]
    assert 0 < picks.count("dark") < picks.count("reached")


def test_run_loop_stops_on_budget_and_records_find():
    arms = [Arm(f"f{i}", p) for i, p in enumerate([0.05, 0.04, 0.03])]
    rng = np.random.default_rng(0)

    def fuzz(arm, sec):
        return {"seconds": sec, "crashes": ["boom"] if arm.name == "f1" and rng.random() < 0.5 else []}

    def attribute(rec, arms_):
        return [a for a in arms_ if a.name == "f1"] if rec["crashes"] else []

    alloc, events = run_loop(arms, budget=600, slice_seconds=60, fuzz=fuzz, reach_of=lambda a: 0.3,
                             attribute=attribute, seed=3)
    assert sum(e["seconds"] for e in events) == pytest.approx(600)
    risk = alloc.residual_risk()
    if arms[1].found:
        assert risk["f1"] == 1.0
    assert all(0 <= v <= 1 for v in risk.values())


def test_deterministic_for_seed():
    def picks(seed):
        arms = [Arm(str(i), 0.01 * (i + 1), reach=0.2) for i in range(5)]
        al = Allocator(arms, seed=seed)
        return [al.choose(60).name for _ in range(50)]
    assert picks(7) == picks(7)


def test_no_sensor_ablation_keeps_prior():
    arms = [Arm("a", 0.05, reach=0.5), Arm("b", 0.04, reach=0.5)]
    alloc = Allocator(arms, seed=0, learn=False)
    alloc.update(arms[0], 5000, 0.5, False)
    assert arms[0].exposure == 0 and alloc.q(arms[0]) == pytest.approx(0.05)
    picks = [alloc.choose(60).name for _ in range(200)]
    assert picks.count("a") > picks.count("b")  # still chasing the prior after 5000 s of silence


def test_explore_every_gives_every_arm_time():
    from harbinger.fuzz.loop import Arm, run_loop
    arms = [Arm("hot", 0.5, reach=1.0)] + [Arm(f"cold{i}", 0.01, reach=1.0) for i in range(3)]
    fuzz = lambda arm, s: {"seconds": s, "crashes": []}
    _, ev = run_loop(arms, 800, 100, fuzz, lambda a: 1.0, lambda r, a: [], explore_every=2)
    names = [e["arm"] for e in ev]
    assert all(f"cold{i}" in names for i in range(3))  # pure sampling would sit on "hot"
    _, ev0 = run_loop([Arm("hot", 0.5, reach=1.0)] + [Arm(f"c{i}", 0.01, reach=1.0) for i in range(3)],
                      800, 100, fuzz, lambda a: 1.0, lambda r, a: [])
    assert sum(e["arm"] == "hot" for e in ev0) > sum(e["arm"] == "hot" for e in ev)
