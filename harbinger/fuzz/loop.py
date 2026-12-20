"""Closed forecaster-fuzzer loop: spend fuzzing CPU where a bug is still most likely to be found.

Each candidate function ("arm") starts with the forecaster's prior p that a crash-site bug sits
there. Fuzzing it is treated as a sensor: every second the fuzzer spends executing the function
without crashing is evidence against a bug being there, so the arm's posterior falls. The
allocator picks the next time slice by Thompson sampling over that posterior, so CPU moves away
from functions that have been exercised hard without result and toward high-prior functions that
have not been tested yet.

Model, per arm i:
  bug present      B_i ~ Bernoulli(p_i)                       (forecast prior)
  detection rate   lam ~ Gamma(shape=a, rate=b)               (per second of *effective* exposure)
  exposure         h_i = sum over slices of seconds * reach_i (reach = share of the corpus that
                                                               executes the function)
  P(no crash so far | B_i = 1) = E[exp(-lam h_i)] = (b / (b + h_i))^a
  posterior q_i = p_i S(h_i) / (p_i S(h_i) + 1 - p_i)
Given no crash, lam | B_i = 1 ~ Gamma(a, b + h_i). The value of a slice of s seconds on arm i is
P(find) = q_i * (1 - exp(-lam * s * reach_i)). The allocator draws lam from its posterior
(Thompson sampling) and uses the expectation over B_i, then takes the argmax: drawing B_i too
would, with priors of a few percent, leave every arm at zero on most draws. Arms whose function no input reaches get a small reach floor, so they are tried rarely
(the fuzzer can still discover a path) instead of never.

The default detection prior (mean 1/1500 per effective second) comes from the oracle arm of the
rediscovery experiment: aimed straight at a known bug, libFuzzer found it in about a third of
10-minute runs.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import numpy as np

REACH_FLOOR = 0.02


@dataclass
class Arm:
    name: str
    prior: float
    reach: float = 0.0          # latest share of corpus inputs that execute the function
    exposure: float = 0.0       # effective seconds: sum of slice seconds x reach
    seconds: float = 0.0        # raw CPU seconds spent focused here
    slices: int = 0
    found: bool = False
    history: list[dict] = field(default_factory=list)


def survival(exposure: float, a: float, b: float) -> float:
    """P(no crash after `exposure` effective seconds | bug present), lam ~ Gamma(a, rate b)."""
    return (b / (b + exposure)) ** a


def posterior(prior: float, exposure: float, a: float, b: float) -> float:
    """P(bug present | no crash after `exposure`)."""
    s = prior * survival(exposure, a, b)
    return s / (s + 1.0 - prior)


class Allocator:
    """Thompson-sampling allocator over arms. Deterministic for a given seed."""

    def __init__(self, arms: list[Arm], a: float = 1.0, b: float = 1500.0, seed: int = 0, learn: bool = True):
        """learn=False is the no-sensor ablation: fuzzing time never lowers a function's posterior,
        so slices follow the prior (and measured reach) alone."""
        if not arms:
            raise ValueError("no arms")
        self.arms, self.a, self.b, self.learn = arms, a, b, learn
        self.rng = np.random.default_rng(seed)

    def q(self, arm: Arm) -> float:
        return 0.0 if arm.found else posterior(arm.prior, arm.exposure, self.a, self.b)

    def choose(self, slice_seconds: float) -> Arm:
        best, best_v = None, -1.0  # v >= 0, so any open arm beats the sentinel
        for arm in self.arms:
            if arm.found:
                continue
            lam = self.rng.gamma(self.a, 1.0 / (self.b + arm.exposure))
            reach = max(arm.reach, REACH_FLOOR)
            v = self.q(arm) * (1.0 - math.exp(-lam * slice_seconds * reach))
            if v > best_v:
                best, best_v = arm, v
        if best is None:  # every arm found; keep fuzzing the highest prior
            best = max(self.arms, key=lambda x: x.prior)
        return best

    def update(self, arm: Arm, seconds: float, reach: float, found: bool) -> None:
        """Record one slice. Exposure uses the mean of reach before and after the slice."""
        before = arm.reach if arm.slices else reach
        if self.learn:
            arm.exposure += seconds * (before + reach) / 2.0
        arm.reach, arm.seconds, arm.slices = reach, arm.seconds + seconds, arm.slices + 1
        arm.found = arm.found or found
        arm.history.append({"seconds": seconds, "reach": reach, "found": found, "q": self.q(arm)})

    def residual_risk(self) -> dict[str, float]:
        """Posterior per function after the campaign: the fuzzer's evidence, fed back to the forecaster."""
        return {x.name: (1.0 if x.found else self.q(x)) for x in self.arms}


def run_loop(arms: list[Arm], budget: float, slice_seconds: float,
             fuzz: Callable[[Arm, float], dict], reach_of: Callable[[Arm], float],
             attribute: Callable[[dict, list[Arm]], list[Arm]], seed: int = 0,
             a: float = 1.0, b: float = 1500.0, log: Path | None = None,
             learn: bool = True, explore_every: int = 0) -> tuple[Allocator, list[dict]]:
    """Spend `budget` seconds in slices chosen by the allocator.

    fuzz(arm, seconds) runs one focused slice and returns a record with 'seconds' and 'crashes';
    reach_of(arm) measures the share of the corpus that executes the arm's function;
    attribute(record, arms) names the arms whose function a crash from that slice implicates.
    explore_every=k makes every k-th slice go to the arm with the least time so far (round robin),
    whatever the posterior says: a floor of even coverage, so a wrong prior cannot starve an arm.
    """
    alloc = Allocator(arms, a=a, b=b, seed=seed, learn=learn)
    for arm in arms:
        if arm.reach == 0.0:
            arm.reach = reach_of(arm)
    spent, events = 0.0, []
    while spent < budget - 1:
        if explore_every and len(events) % explore_every == explore_every - 1:
            arm = min(arms, key=lambda x: (x.seconds, x.name))
        else:
            arm = alloc.choose(slice_seconds)
        sec = min(slice_seconds, budget - spent)
        rec = fuzz(arm, sec)
        hit = attribute(rec, arms)
        for other in hit:
            if other is not arm:
                alloc.update(other, 0.0, other.reach, True)
        alloc.update(arm, rec["seconds"], reach_of(arm), arm in hit)
        spent += rec["seconds"]
        ev = {"t": round(spent, 1), "arm": arm.name, "seconds": rec["seconds"], "reach": round(arm.reach, 4),
              "q": round(alloc.q(arm), 6), "found": [x.name for x in hit], "record": rec}
        events.append(ev)
        if log:
            with log.open("a") as f:
                f.write(f"{ev['t']}\t{arm.name}\treach={ev['reach']}\tq={ev['q']}\tfound={ev['found']}\n")
    return alloc, events
