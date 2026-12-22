"""Adaptive harness scheduling: move fuzzing time to the harnesses that are still making progress.

A project has many fuzz harnesses and nobody knows which one holds the next bug. A fixed split
(even, or weighted by the forecast) decides once. This scheduler decides every slice, from two
signals:

- the forecast: how much predicted risk each harness's inputs reach (its weight w_h, the same
  number the forecast split uses), and
- feedback: how fast each harness is still finding new behaviour (new queue entries per second,
  AFL++'s own measure of progress). A harness that has stopped finding new paths has, as far as
  the fuzzer can tell, mostly been explored; one that keeps finding them is still at a frontier,
  and in Harbinger's coverage study newly reached functions crash 4.8x more often than the rest.

Model, per harness h: discoveries in a slice of t seconds ~ Poisson(r_h t), r_h ~ Gamma(a + D_h,
b + T_h), where D_h and T_h are the harness's discoveries and seconds, discounted by `decay` each
time it runs again (discovery rates fall as a campaign goes on, so old slices should count less).
Each slice: warm-up first (every harness once, in forecast order, so none is starved), then
Thompson sampling of score_h = r_h x (floor / n + (1 - floor) w_h): with equal progress the time
follows the forecast split, and it shifts toward harnesses that keep discovering. A new crash
counts as `crash_bonus` discoveries. T_h counts fuzzing seconds only: a campaign restarted after
eviction first re-runs its queue (AFL++'s dry run) and finds nothing new meanwhile, and charging
that to its rate made every restart look like a dry harness (on the rediscovery traces 67-84% of
restart slices read zero discoveries against 8-18% of slices of campaigns still alive, so the
posterior mostly learned which campaigns happened to be alive).

The fuzzing itself is a pool of AFL++ processes paused and resumed between slices
(rig.AflPool), so switching harness costs nothing; restarting a campaign each slice (the first
closed loop) re-ran every queue entry and threw away AFL++'s own scheduling state.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

import numpy as np


@dataclass
class Harness:
    name: str
    weight: float  # forecast share (sums to 1 over harnesses); equal weights = no forecast
    seconds: float = 0.0
    slices: int = 0
    disc: float = 0.0  # discounted discoveries
    expo: float = 0.0  # discounted seconds
    crashes: int = 0
    history: list[dict] = field(default_factory=list)


class Scheduler:
    POLICIES = ("adapt", "even", "forecast")

    def __init__(self, harnesses: list[Harness], a: float = 1.0, b: float = 30.0, decay: float = 0.7,
                 floor: float = 0.5, crash_bonus: float = 5.0, seed: int = 0, policy: str = "adapt"):
        """Prior rate a/b discoveries per second (1 per 30 s) is weak: one warm-up slice dominates it.
        policy "even" and "forecast" are the no-feedback ablations on the same machinery (same pool,
        warm-up and slices): after warm-up the next slice goes to the harness furthest below its fixed
        share (equal, or the forecast share), so only the use of feedback differs from "adapt"."""
        if not harnesses:
            raise ValueError("no harnesses")
        if policy not in self.POLICIES:
            raise ValueError(f"policy must be one of {self.POLICIES}")
        self.h, self.a, self.b, self.decay, self.floor, self.bonus = harnesses, a, b, decay, floor, crash_bonus
        self.policy = policy
        self.rng = np.random.default_rng(seed)

    def share(self, x: Harness) -> float:
        return self.floor / len(self.h) + (1 - self.floor) * x.weight

    def choose(self) -> Harness:
        cold = [x for x in self.h if x.slices == 0]
        if cold:  # warm-up: every harness once, highest forecast weight first
            return max(cold, key=lambda x: (x.weight, x.name))
        if self.policy != "adapt":
            total = sum(x.seconds for x in self.h)
            target = (lambda x: 1 / len(self.h)) if self.policy == "even" else self.share
            return max(self.h, key=lambda x: (target(x) * total - x.seconds, target(x), x.name))
        return max(self.h, key=lambda x: self.rng.gamma(self.a + x.disc, 1.0 / (self.b + x.expo)) * self.share(x))

    def update(self, x: Harness, seconds: float, discoveries: int, crashes: int,
               exposure: float | None = None) -> None:
        """exposure: seconds of the slice the harness was actually fuzzing (default: all of it). A
        restarted AFL++ campaign first re-runs its whole queue, finding nothing new; charging that
        to its rate made every restart look like a dry harness. A slice with no fuzzing at all
        teaches nothing, so it leaves the posterior as it was (no decay either)."""
        exposure = seconds if exposure is None else max(min(exposure, seconds), 0.0)
        if exposure > 0 or discoveries or crashes:
            x.disc = x.disc * self.decay + discoveries + self.bonus * crashes
            x.expo = x.expo * self.decay + exposure
        x.seconds += seconds
        x.slices += 1
        x.crashes += crashes
        x.history.append({"seconds": round(seconds, 1), "new": discoveries, "crashes": crashes})


def slice_plan(budget: float, n: int, min_slice: float = 30.0) -> tuple[float, float]:
    """(warm-up slice, later slice) seconds: warm-up takes about a quarter of the budget in total,
    later slices are about twice the even share of one round, never under `min_slice`."""
    warm = max(min_slice, budget / (4 * n))
    later = max(min_slice, budget / (2 * n))
    return warm, later


def run_schedule(sched: Scheduler, budget: float, fuzz: Callable[[Harness, float], dict],
                 min_slice: float = 30.0, grow: bool = False) -> list[dict]:
    """Spend `budget` seconds. fuzz(h, seconds) runs h for that long and returns a record with
    'seconds' (actually spent), 'new' (new queue entries) and 'crashes' (new distinct crashes), and
    optionally 'fuzz_seconds' (the part spent fuzzing, e.g. minus a restarted campaign's dry run).
    grow=True doubles the slice each time the same harness is chosen again in a row (up to 8x, and
    never past a quarter of the budget): a harness the scheduler keeps choosing gets the long
    uninterrupted runs some bugs need, while a switch resets the slice."""
    warm, later = slice_plan(budget, len(sched.h), min_slice)
    spent, events, prev, streak = 0.0, [], None, 0
    while spent < budget - 1:
        x = sched.choose()
        streak = streak + 1 if (x is prev and x.slices > 1) else 0
        prev = x
        base = warm if x.slices == 0 else later
        if grow and streak:
            base = min(base * 2 ** min(streak, 3), max(budget / 4, base))
        sec = min(base, budget - spent)
        rec = fuzz(x, sec)
        took = max(float(rec.get("seconds", sec)), 0.5 * sec)  # a slice that ends early still costs budget
        fz = rec.get("fuzz_seconds")
        sched.update(x, took, int(rec.get("new", 0)), int(rec.get("crashes", 0)),
                     None if fz is None else float(fz))
        spent += took
        events.append({"t": round(spent, 1), "harness": x.name, "seconds": round(took, 1),
                       "new": int(rec.get("new", 0)), "crashes": int(rec.get("crashes", 0)),
                       "fuzz": round(float(fz if fz is not None else took), 1)})
    return events
