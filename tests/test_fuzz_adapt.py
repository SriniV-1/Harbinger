from harbinger.fuzz.adapt import Harness, Scheduler, run_schedule, slice_plan


def test_warm_up_covers_every_harness_in_forecast_order():
    hs = [Harness("a", 0.1), Harness("b", 0.6), Harness("c", 0.3)]
    s = Scheduler(hs)
    order = []
    for _ in range(3):
        x = s.choose()
        order.append(x.name)
        s.update(x, 30, 0, 0)
    assert order == ["b", "c", "a"]


def test_time_moves_to_the_harness_still_discovering():
    hs = [Harness("dry", 0.5), Harness("frontier", 0.5)]
    rates = {"dry": 0.0, "frontier": 0.5}
    s = Scheduler(hs, floor=0.0, seed=1)
    events = run_schedule(s, 1200, lambda x, sec: {"seconds": sec, "new": int(rates[x.name] * sec), "crashes": 0})
    by = {h.name: h.seconds for h in hs}
    assert by["frontier"] > 3 * by["dry"]
    assert sum(e["seconds"] for e in events) >= 1199


def test_forecast_breaks_ties_and_old_progress_decays():
    hs = [Harness("lo", 0.2), Harness("hi", 0.8)]
    s = Scheduler(hs, floor=0.0, seed=2)
    run_schedule(s, 1200, lambda x, sec: {"seconds": sec, "new": 3, "crashes": 0})
    assert hs[1].seconds > hs[0].seconds  # equal progress: the forecast decides
    h = Harness("x", 1.0)
    s2 = Scheduler([h], decay=0.5)
    s2.update(h, 60, 100, 0)
    s2.update(h, 60, 0, 0)
    assert h.disc == 50 and h.expo == 90


def test_slice_plan():
    assert slice_plan(1800, 14) == (32.142857142857146, 64.28571428571429)
    assert slice_plan(600, 13) == (30.0, 30.0)


def test_short_slices_still_cost_budget():
    s = Scheduler([Harness("a", 1.0)])
    ev = run_schedule(s, 300, lambda x, sec: {"seconds": 0.0, "new": 0, "crashes": 0})
    assert len(ev) <= 300 / 15 + 1


def test_fixed_policies_ignore_feedback_and_hold_their_shares():
    weights = [0.02] * 5 + [0.18] * 5  # sums to 1
    for policy in ("even", "forecast"):
        hs = [Harness(f"h{i}", w) for i, w in enumerate(weights)]
        s = Scheduler(hs, floor=0.0, policy=policy)
        # feedback says h0 is the only harness still discovering: the fixed policies must not care
        run_schedule(s, 6000, lambda x, sec: {"seconds": sec, "new": 100 if x.name == "h0" else 0, "crashes": 0})
        tot = sum(x.seconds for x in hs)
        for x in hs:
            want = 0.1 if policy == "even" else x.weight
            assert abs(x.seconds / tot - want) < 0.05


def test_grow_lengthens_repeated_slices_and_resets_on_switch():
    hs = [Harness(f"h{i}", 1 / 8) for i in range(8)]  # later slice 250 s, cap 1000 s
    s = Scheduler(hs, floor=0.0, seed=0)
    ev = run_schedule(s, 4000, lambda x, sec: {"seconds": sec, "new": 200 if x.name == "h3" else 0, "crashes": 0},
                      grow=True)
    lens = [e["seconds"] for e in ev[8:]]  # after warm-up
    assert max(lens) > 250 and max(lens) <= 1000
    plain = run_schedule(Scheduler([Harness(f"h{i}", 1 / 8) for i in range(8)], floor=0.0, seed=0), 4000,
                         lambda x, sec: {"seconds": sec, "new": 200 if x.name == "h3" else 0, "crashes": 0})
    assert max(e["seconds"] for e in plain) <= 250
