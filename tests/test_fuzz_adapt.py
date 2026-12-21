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
