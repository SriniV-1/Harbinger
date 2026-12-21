"""Pooled comparison of two fuzzing setups over many known bugs.

Bugs differ wildly in difficulty (some fall in seconds to every setup, most to none), so trials are
compared within each bug and the per-bug evidence is pooled:

- Cochran-Mantel-Haenszel test on the per-bug 2x2 tables (setup x found), with the
  Mantel-Haenszel common odds ratio;
- a stratified permutation test: within each bug, the setup labels of its trials are shuffled,
  which keeps every bug's difficulty and trial counts fixed. The statistic is the difference in
  total finds. Exact enough at 20,000 shuffles and makes no large-sample assumption, which
  matters when finds are rare.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import stats


@dataclass
class Comparison:
    a: str
    b: str
    finds_a: int
    trials_a: int
    finds_b: int
    trials_b: int
    bugs: int  # bugs where both setups ran
    informative: int  # bugs where at least one trial of either setup found the bug
    bugs_found_a: int
    bugs_found_b: int
    mh_odds_ratio: float  # b vs a; > 1 means b finds more
    cmh_p: float
    perm_p: float  # two-sided


def trials(df: pd.DataFrame, a: str, b: str) -> pd.DataFrame:
    """One row per (stratum, arm, trial) with a boolean `found`, for bugs both arms ran.
    The stratum is project + bug, so a bug id can repeat across projects safely."""
    d = df[df.arm.isin([a, b])].copy()
    d["stratum"] = (d["project"].astype(str) if "project" in d else "") + "/" + d.vuln_id.astype(str)
    d["found"] = d.found.astype(str).str.lower().isin(["true", "1"])
    both = d.groupby("stratum").arm.nunique()
    return d[d.stratum.isin(both[both == 2].index)]


def cmh(d: pd.DataFrame, a: str, b: str) -> tuple[float, float]:
    """Mantel-Haenszel common odds ratio (b vs a) and the CMH chi-square p (continuity corrected)."""
    num = den = dev = var = 0.0
    for _, g in d.groupby("stratum"):
        x_b, n_b = g[g.arm == b].found.sum(), (g.arm == b).sum()
        x_a, n_a = g[g.arm == a].found.sum(), (g.arm == a).sum()
        n, m = n_a + n_b, x_a + x_b
        if n < 2 or m in (0, n):
            continue  # no finds (or only finds) in this bug: carries no information
        num += x_b * (n_a - x_a) / n
        den += x_a * (n_b - x_b) / n
        dev += x_b - n_b * m / n
        var += n_a * n_b * m * (n - m) / (n * n * (n - 1))
    if var == 0:
        return float("nan"), 1.0
    odds = num / den if den else float("inf")
    chi = (abs(dev) - 0.5) ** 2 / var if abs(dev) > 0.5 else 0.0
    return odds, float(stats.chi2.sf(chi, 1))


def permutation_p(d: pd.DataFrame, a: str, b: str, n: int = 20000, seed: int = 0) -> float:
    """Two-sided p for (finds of b - finds of a), shuffling arm labels within each bug."""
    rng = np.random.default_rng(seed)
    groups = [(g.found.to_numpy(dtype=int), int((g.arm == b).sum())) for _, g in d.groupby("stratum")]
    groups = [(f, k) for f, k in groups if 0 < f.sum() < len(f)]  # uninformative bugs add nothing
    if not groups:
        return 1.0
    observed = int(d[d.arm == b].found.sum() - d[d.arm == a].found.sum())
    total = np.zeros(n)
    for f, k in groups:
        # finds that land in b's k slots after a random relabelling: hypergeometric draw
        draws = rng.hypergeometric(int(f.sum()), len(f) - int(f.sum()), k, size=n)
        total += 2 * draws - f.sum()  # (b finds) - (a finds) = draws - (sum - draws)
    return float((np.abs(total) >= abs(observed) - 1e-9).mean())


def compare(df: pd.DataFrame, a: str, b: str, n_perm: int = 20000) -> Comparison:
    d = trials(df, a, b)
    per_bug = d.groupby(["stratum", "arm"]).found.sum().unstack(fill_value=0)
    odds, p = cmh(d, a, b)
    return Comparison(
        a=a, b=b,
        finds_a=int(d[d.arm == a].found.sum()), trials_a=int((d.arm == a).sum()),
        finds_b=int(d[d.arm == b].found.sum()), trials_b=int((d.arm == b).sum()),
        bugs=int(d.stratum.nunique()), informative=int((per_bug.sum(axis=1) > 0).sum()) if len(per_bug) else 0,
        bugs_found_a=int((per_bug.get(a, 0) > 0).sum()) if len(per_bug) else 0,
        bugs_found_b=int((per_bug.get(b, 0) > 0).sum()) if len(per_bug) else 0,
        mh_odds_ratio=odds, cmh_p=p, perm_p=permutation_p(d, a, b, n_perm),
    )
