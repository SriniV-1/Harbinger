"""Pool rediscovery trials of two setups across projects and test whether one re-finds more bugs.

  python scripts/compare_arms.py --a afl_all --b afl_pick \
      --csv Little-CMS=results/fuzz/rediscovery/Little-CMS_pick_round1.csv \
      --csv Little-CMS=results/fuzz/rediscovery/Little-CMS_ci.csv ... --out results/fuzz/rediscovery/harness_choice.md

Several CSVs of one project are stacked (e.g. a snapshot of an earlier round plus the live file);
each file keeps only rows of the two setups. See harbinger/fuzz/compare.py for the tests used.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from harbinger.fuzz.compare import compare


def load(specs: list[str], arms: set[str]) -> pd.DataFrame:
    parts = []
    for spec in specs:
        project, path = spec.split("=", 1)
        d = pd.read_csv(path)
        d = d[d.arm.isin(arms)].copy()
        d["project"] = project
        d["source"] = Path(path).name
        parts.append(d)
    return pd.concat(parts, ignore_index=True)


def fmt(c, label: str) -> str:
    odds = "n/a" if c.mh_odds_ratio != c.mh_odds_ratio else f"{c.mh_odds_ratio:.2f}"
    return (f"| {label} | {c.bugs} ({c.informative}) | {c.finds_a}/{c.trials_a} | {c.finds_b}/{c.trials_b} | "
            f"{c.bugs_found_a} / {c.bugs_found_b} | {odds} | {c.cmh_p:.3f} | {c.perm_p:.3f} |")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--a", default="afl_all")
    ap.add_argument("--b", default="afl_pick")
    ap.add_argument("--csv", action="append", required=True, help="PROJECT=path (repeatable)")
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args()
    df = load(a.csv, {a.a, a.b})
    lines = [f"# {a.b} vs {a.a}: pooled rediscovery comparison", "",
             "Trials are compared within each known bug (same version, harnesses, seeds and budget), then pooled. "
             "Bugs: run by both setups (in brackets: found by at least one trial, the only ones that carry evidence). "
             f"Odds ratio > 1 means {a.b} re-finds more (Mantel-Haenszel); p values are two-sided "
             "(CMH chi-square, and a within-bug permutation test with 20,000 shuffles).", "",
             f"| Project | Bugs | {a.a} finds | {a.b} finds | Distinct bugs found ({a.a} / {a.b}) | Odds ratio | CMH p | Permutation p |",
             "|---|---|---|---|---|---|---|---|"]
    for project, d in df.groupby("project", sort=False):
        lines.append(fmt(compare(d, a.a, a.b), project))
    lines.append(fmt(compare(df, a.a, a.b), "**All projects**"))
    lines += ["", "Sources: " + ", ".join(sorted(set(df.source)))]
    text = "\n".join(lines) + "\n"
    print(text)
    if a.out:
        a.out.write_text(text)


if __name__ == "__main__":
    main()
