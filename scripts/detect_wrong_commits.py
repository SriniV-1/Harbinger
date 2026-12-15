"""Flag likely wrong OSV fix commits, score the rule on reviewed labels, apply it to every pair.

Writes results/labels/wrong_commit.md and results/labels/wrong_commit_flags.csv.
Usage: python scripts/detect_wrong_commits.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from harbinger.labels.root_cause import load_labels  # noqa: E402
from harbinger.labels.wrong_commit import commit_evidence, flag  # noqa: E402

OUT = Path("results/labels")


def repo_of(project: str) -> Path:
    return Path(".cache/repos") / (project.replace("/", "__") + ".git")


def confusion(df: pd.DataFrame, col: str) -> dict:
    t, p = df.truth, df[col]
    tp, fp, fn = int((t & p).sum()), int((~t & p).sum()), int((t & ~p).sum())
    return {"rule": col, "flagged": int(p.sum()), "tp": tp, "fp": fp, "fn": fn,
            "precision": tp / max(tp + fp, 1), "recall": tp / max(tp + fn, 1)}


def main() -> None:
    pairs = pd.read_pickle(OUT / "agreement.pkl")
    rows = []
    for r in pairs.itertuples():
        ev = commit_evidence(repo_of(r.project), r.sha)
        rows.append({"vuln_id": r.vuln_id, "sha": r.sha, "project": r.project,
                     "crash_frame_patched": r.crash_frame_patched,
                     **flag(ev, list(r.frames), bool(r.crash_frame_patched))})
    flags = pd.DataFrame(rows)
    flags.to_csv(OUT / "wrong_commit_flags.csv", index=False)

    labels = load_labels(Path("data/root_cause_labels.csv"))
    ev = labels.merge(flags, on=["vuln_id", "sha"], how="left")
    ev["truth"] = ev.relation.eq("wrong_commit")
    scores = pd.DataFrame([confusion(ev, c) for c in ("flag_rule", "flag_strict")])

    n = len(flags)
    lines = ["# Wrong fix-commit detector", "",
             f"Rule fixed before scoring (see `harbinger/labels/wrong_commit.py`). Applied to {n:,} "
             "(OSS-Fuzz bug, OSV fix commit) pairs in 24 projects.", "",
             "## Against reviewed labels", "",
             f"{len(ev)} reviewed ambiguous fixes, {int(ev.truth.sum())} judged wrong commits. "
             "Small sample: treat precision and recall as rough.", "",
             "| rule | flagged | true pos | false pos | missed | precision | recall |",
             "|---|---|---|---|---|---|---|"]
    for s in scores.itertuples():
        lines.append(f"| {s.rule} | {s.flagged} | {s.tp} | {s.fp} | {s.fn} | {s.precision:.0%} | {s.recall:.0%} |")
    lines += ["", "## On every pair", "",
              f"- base rule flags {int(flags.flag_rule.sum())} of {n:,} ({flags.flag_rule.mean():.1%})",
              f"- strict rule flags {int(flags.flag_strict.sum())} ({flags.flag_strict.mean():.1%})",
              f"- crash frame named somewhere in diff or message: {flags.frame_named.mean():.1%}",
              f"- message speaks of a fuzz/sanitizer bug: {flags.bug_message.mean():.1%}", "",
              "By project (strict rule share flagged):", ""]
    by = flags.groupby("project").flag_strict.mean().sort_values(ascending=False)
    lines += [f"- {p}: {v:.0%}" for p, v in by.items()]
    miss = ev[ev.truth & ~ev.flag_strict]
    if len(miss):
        lines += ["", "Wrong commits the strict rule misses: " + ", ".join(miss.vuln_id)]
    fp = ev[~ev.truth & ev.flag_strict]
    if len(fp):
        lines += ["", "Real fixes it flags: " + ", ".join(f"{v} ({r})" for v, r in zip(fp.vuln_id, fp.relation))]
    (OUT / "wrong_commit.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
