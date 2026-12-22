"""Offline replay of the adaptive harness scheduler on recorded rediscovery traces (no fuzzing).

For every bug in results/fuzz/rediscovery/<project>_ci.csv this rebuilds a simple world from the
recorded loop traces:
- each harness discovers new queue entries at its own rate, falling with campaign age
  (rate_h x (age / 60 s) ^ -alpha), rate_h estimated from slices of campaigns that were still
  alive (the cleanest readings in the traces), alpha fitted on all of them;
- the bug is found with hazard lambda_b per second of fuzzing on the bug's harness, fitted from
  every arm's (found, bug harness share) for that bug;
- the pool keeps `max_alive` campaigns; a restarted campaign first re-runs its queue (dry run,
  `dry` seconds, no discoveries).
Measurement is replayed two ways: "afl stats" (what the scheduler saw before the fix: corpus_found
from fuzzer_stats, which AFL++ rewrites only every 60 s, so a slice reads what was written at its
start, and a restart reads 0 for its dry run) and "live" (queue entries counted at slice end,
exposure = seconds after the dry run).

Outputs, per policy: mean share of fuzzing time on the bug's harness and the expected number of
bugs found (sum over bugs and trials of 1 - exp(-lambda_b x seconds)). The hazard model is an
assumption, and the traces hold few informative bugs (most are found by every arm or by none), so
small differences between variants here are not evidence; large ones only show what the model
implies.

  python scripts/replay_schedule.py --project Little-CMS --trials 20
"""
from __future__ import annotations

import argparse
import collections
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize_scalar

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from harbinger.fuzz.adapt import Harness, Scheduler, run_schedule  # noqa: E402

ARMS = ["afl_all", "afl_pick", "afl_rr", "afl_rr_pick", "afl_adapt", "afl_adapt_grow"]


def lru_kinds(trace: list, max_alive: int = 2) -> list[str]:
    """fresh / alive / restart for each slice of a recorded trace (the pool's LRU replayed)."""
    alive, seen, out = [], set(), []
    for e in trace:
        h = e[1]
        out.append("fresh" if h not in seen else "alive" if h in alive else "restart")
        seen.add(h)
        if h in alive:
            alive.remove(h)
        alive = (alive + [h])[-max_alive:]
    return out


def fit_world(d: pd.DataFrame, max_alive: int, dry: float) -> tuple[dict, float]:
    """{bug: {harness: rate}} and the age exponent alpha. Rates come from slices of campaigns that
    were still alive (any pool arm); a harness with fewer than two such slices falls back on its
    restart slices (minus the dry run), and with none of those on the bug's median rate."""
    obs = collections.defaultdict(list)  # (bug, harness) -> [(new, seconds, age)]
    back = collections.defaultdict(lambda: [0.0, 0.0])
    every = collections.defaultdict(set)
    for r in d[d.loop_trace.notna()].itertuples():
        tr = json.loads(r.loop_trace)
        age, prev = collections.Counter(), 0.0
        for (t, h, nw, *_), k in zip(tr, lru_kinds(tr, max_alive)):
            s = t - prev
            prev = t
            every[r.vuln_id].add(h)
            if k == "alive":
                obs[(r.vuln_id, h)].append((nw, s, age[h] + s / 2))
            elif k == "restart" and s > dry:
                back[(r.vuln_id, h)][0] += nw
                back[(r.vuln_id, h)][1] += s - dry
            age[h] += s
    rows = [(b, h, n, s, a) for (b, h), v in obs.items() for n, s, a in v]
    df = pd.DataFrame(rows, columns=["bug", "h", "new", "s", "age"])
    best = (None, -np.inf)
    for alpha in np.linspace(0, 1.5, 16):  # Poisson profile likelihood over alpha
        g = df.assign(x=df.s * (df.age / 60).clip(lower=1) ** -alpha)
        rate = g.groupby(["bug", "h"]).new.transform("sum") / g.groupby(["bug", "h"]).x.transform("sum")
        mu = (rate * g.x).clip(lower=1e-9)
        ll = float(np.sum(g.new * np.log(mu) - mu))
        if ll > best[1]:
            best = (alpha, ll)
    alpha = best[0]
    g = df.assign(x=df.s * (df.age / 60).clip(lower=1) ** -alpha)
    rates = (g.groupby(["bug", "h"]).new.sum() / g.groupby(["bug", "h"]).x.sum()).to_dict()
    world = collections.defaultdict(dict)
    for (b, h), v in rates.items():
        if len(obs[(b, h)]) >= 2:
            world[b][h] = v
    for b, hs in every.items():
        for h in hs - set(world[b]):
            n, x = back.get((b, h), (0.0, 0.0))
            if x > 0:
                world[b][h] = n / x
        med = float(np.median(list(world[b].values()))) if world[b] else 0.1
        for h in hs - set(world[b]):
            world[b][h] = med
    return world, alpha


def fit_hazard(d: pd.DataFrame, budget: float) -> dict:
    out = {}
    for b, g in d[d.bug_harness_share.notna()].groupby("vuln_id"):
        k, s = g.found.values.astype(float), g.bug_harness_share.values * budget
        if k.sum() == 0:
            out[b] = 0.0
            continue
        f = lambda lg: -np.sum(k * np.log(np.clip(1 - np.exp(-np.exp(lg) * s), 1e-12, 1)) - (1 - k) * np.exp(lg) * s)
        out[b] = float(np.exp(minimize_scalar(f, bounds=(-20, 5), method="bounded").x))
    return out


def weights_of(d: pd.DataFrame, bug: str) -> dict:
    row = d[(d.vuln_id == bug) & (d.arm == "afl_pick")]
    if not len(row):
        return {}
    return {k: float(v) for k, v in (x.split(":") for x in row.focus.iloc[0].split(" | "))}


def simulate(rates: dict, w: dict, budget: float, policy: str, live: bool, seed: int, alpha: float,
             max_alive: int = 2, dry: float = 15.0, grow: bool = False, **kw) -> dict:
    rng = np.random.default_rng(seed)
    names = sorted(rates)
    tot = sum(w.get(h, 0) for h in names) or 1
    hs = [Harness(h, weight=(w.get(h, 1 / len(names)) / tot) if policy != "even" else 1 / len(names)) for h in names]
    sched = Scheduler(hs, floor=kw.pop("floor", 0.0), seed=seed, policy={"even": "even", "forecast": "forecast"}.get(policy, "adapt"), **kw)
    st = {h: {"age": 0.0, "found": 0, "stat": 0, "write": None, "fuzz": 0.0} for h in names}
    alive: list[str] = []
    clock = [0.0]

    def fuzz(x, sec):
        s, h = st[x.name], x.name
        restart = h not in alive
        if h in alive:
            alive.remove(h)
        alive.append(h)
        while len(alive) > max_alive:
            alive.pop(0)
        t0, d = clock[0], 0.0
        if restart:
            d = min(dry, sec)
            s["found"], s["stat"], s["write"] = 0, 0, t0 + d  # stats written once the dry run ends
        f = sec - d
        lam = rates[h] * ((s["age"] + f / 2) / 60 + 1) ** -alpha * f
        n = int(rng.poisson(max(lam, 0)))
        if not restart and t0 - s["write"] >= 60:  # resumed: AFL++ rewrites stats at once
            s["stat"], s["write"] = s["found"], t0
        s["found"] += n
        while s["write"] + 60 <= t0 + sec:  # then every 60 s (state at that moment, ~ linear)
            s["write"] += 60
            frac = min(max((s["write"] - t0 - d) / max(f, 1e-9), 0), 1)
            s["stat"] = s["found"] - n + int(round(n * frac))
        s["age"] += f
        s["fuzz"] += f
        clock[0] += sec
        if live:
            return {"seconds": sec, "new": n, "crashes": 0, "fuzz_seconds": f}
        prev = s.get("seen", 0) if not restart else 0
        s["seen"] = s["stat"]
        return {"seconds": sec, "new": max(s["stat"] - prev, 0), "crashes": 0}

    run_schedule(sched, budget, fuzz, grow=grow)
    return {h: st[h]["fuzz"] for h in names}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", default="Little-CMS")
    ap.add_argument("--trials", type=int, default=20)
    ap.add_argument("--budget", type=float, default=1800)
    ap.add_argument("--max-alive", type=int, default=2)
    ap.add_argument("--dry", type=float, default=15.0, help="seconds a restarted campaign spends re-running its queue")
    a = ap.parse_args()
    d = pd.read_csv(Path(__file__).resolve().parents[1] / f"results/fuzz/rediscovery/{a.project}_ci.csv")
    d = d[d.arm.isin(ARMS)]
    world, alpha = fit_world(d, a.max_alive, a.dry)
    haz = fit_hazard(d, a.budget)
    harness_of = d.groupby("vuln_id").harness.first().to_dict()
    variants = {
        "rr even": dict(policy="even", live=True),
        "rr forecast": dict(policy="forecast", live=True),
        "adapt, afl stats (before)": dict(policy="adapt", live=False),
        "adapt, live count (after)": dict(policy="adapt", live=True),
        "adapt live, b=300": dict(policy="adapt", live=True, b=300.0),
        "adapt live, decay=0.9": dict(policy="adapt", live=True, decay=0.9),
        "adapt live, floor=0.5": dict(policy="adapt", live=True, floor=0.5),
        "adapt live, grow": dict(policy="adapt", live=True, grow=True),
    }
    print(f"{a.project}: {len(world)} bugs with rates, age exponent alpha={alpha:.2f}, "
          f"bugs with nonzero hazard: {sum(v > 0 for v in haz.values())}")
    for name, v in variants.items():
        shares, exp_found = [], 0.0
        for bug, rates in world.items():
            hb = harness_of.get(bug)
            if hb not in rates:
                continue
            w = weights_of(d, bug)
            for t in range(a.trials):
                fz = simulate(rates, w, a.budget, seed=t, alpha=alpha, max_alive=a.max_alive, dry=a.dry, **dict(v))
                shares.append(fz[hb] / max(sum(fz.values()), 1))
                exp_found += 1 - np.exp(-haz.get(bug, 0) * fz[hb])
        print(f"  {name:28s} bug-harness share {np.mean(shares):.3f}   expected finds per trial-set "
              f"{exp_found / a.trials:.2f}")


if __name__ == "__main__":
    main()
