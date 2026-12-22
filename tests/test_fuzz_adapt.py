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


def test_slices_without_fuzzing_teach_nothing_and_dry_runs_are_not_charged():
    h = Harness("x", 1.0)
    s = Scheduler([h], decay=0.5)
    s.update(h, 60, 10, 0)
    s.update(h, 60, 0, 0, exposure=0.0)  # all dry run (a restarted campaign re-running its queue)
    assert (h.disc, h.expo, h.seconds, h.slices) == (10, 60, 120, 2)
    s.update(h, 60, 4, 0, exposure=20.0)  # only 20 s of fuzzing: rate counted over those
    assert (h.disc, h.expo) == (9, 50)


def test_restarted_harness_is_not_mistaken_for_a_dry_one():
    # two harnesses discover at the same true rate; "b" restarts every slice and spends 20 s of each
    # re-running its queue. Charged for the whole slice it looks a third slower and loses time;
    # with fuzz_seconds as exposure the split stays even
    def fuzz(x, sec):
        f = sec - 20 if x.name == "b" else sec
        return {"seconds": sec, "new": int(0.5 * f), "crashes": 0, "fuzz_seconds": f}

    def share_b(use_exposure):
        hs = [Harness("a", 0.5), Harness("b", 0.5)]
        tot = 0.0
        for seed in range(20):
            for x in hs:
                x.seconds = x.slices = x.disc = x.expo = 0
            s = Scheduler(hs, floor=0.0, seed=seed)
            go = fuzz if use_exposure else (lambda x, sec: {k: v for k, v in fuzz(x, sec).items() if k != "fuzz_seconds"})
            ev = run_schedule(s, 3000, go, min_slice=60)
            tot += sum(e["seconds"] for e in ev if e["harness"] == "b") / sum(e["seconds"] for e in ev)
        return tot / 20

    assert share_b(False) < 0.4
    assert 0.4 < share_b(True) < 0.6
