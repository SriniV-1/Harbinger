"""Forecast-guided fuzzing campaign for one project, with an unfocused control arm.

  python scripts/fuzz_campaign.py --recipe configs/fuzz/lcms.yaml --seconds 300 --top 5

1. Fetch the project at HEAD and its OSS-Fuzz harness sources; build with ASan+UBSan.
2. Take the project's top --top reachable live forecast targets. For each, probe every
   harness on the seed corpus (-runs=0 -focus_function) and keep the --per-target
   harnesses whose seeds execute it most.
3. Focused arm: each (harness, target) pair runs --seconds with -focus_function.
   Control arm: the same harnesses, same count, same seconds, no focus.
4. Bucket crashes by sanitizer kind + top project frames; write summary.md and meta.json
   under results/fuzz/campaigns/<project>/.

Crashes are only written to disk. Nothing is reported to any project: Srini reviews every
bucket and decides whether and how to disclose.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from harbinger.fuzz.rig import Recipe, build, collect_seeds, pair_targets, run_pairs, summarize  # noqa: E402

OSS_FUZZ = "https://github.com/google/oss-fuzz"


def shallow_clone(url: str, dest: Path, sparse: str | None = None) -> str:
    if not dest.exists():
        cmd = ["git", "clone", "--depth=1", "--filter=blob:none"]
        if sparse:
            cmd.append("--sparse")
        subprocess.run([*cmd, url, str(dest)], check=True)
        if sparse:
            subprocess.run(["git", "-C", str(dest), "sparse-checkout", "set", sparse], check=True)
    return subprocess.run(["git", "-C", str(dest), "rev-parse", "HEAD"], check=True,
                          capture_output=True, text=True).stdout.strip()


def pick_targets(csv: Path, project: str, top: int) -> list[str]:
    df = pd.read_csv(csv)
    df = df[(df.project == project) & (df.fuzz_reachable == 1)]
    return df.sort_values("p_crash", ascending=False).name.head(top).tolist()


def arm_lines(name: str, records: list[dict]) -> list[str]:
    buckets = summarize(records)
    crashed = sum(r["crash"] is not None for r in records)
    lines = [f"### {name}: {len(records)} runs, {crashed} crashed, {len(buckets)} distinct buckets", ""]
    for r in records:
        c = r["crash"]
        what = f"{c.kind} in {' <- '.join(c.frames[:3])}" if c else "no crash"
        lines.append(f"- {r['harness']} focus={r['target'] or '-'}: cov {r['cov']}, {what}")
    return lines + [""]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--recipe", required=True, type=Path)
    ap.add_argument("--targets", type=Path, default=Path("results/fuzz/live_crash_targets.csv"))
    ap.add_argument("--seconds", type=int, default=300)
    ap.add_argument("--top", type=int, default=5)
    ap.add_argument("--per-target", type=int, default=2)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--work", type=Path, default=Path(".cache/fuzzwork"))
    a = ap.parse_args()

    r = Recipe.load(a.recipe)
    name = r.project.split("/")[-1]
    src = a.work / "src" / name
    src_sha = shallow_clone(r.repo, src)
    of_sha = shallow_clone(OSS_FUZZ, a.work / "oss-fuzz", sparse=f"projects/{r.oss_fuzz_project}")
    harness_dir = a.work / "oss-fuzz" / "projects" / r.oss_fuzz_project
    binaries = build(r, src, harness_dir, a.work / "build" / name, jobs=a.jobs)
    if not binaries:
        raise SystemExit("build produced no harness binaries")
    seeds = collect_seeds(r, src, a.work / "seeds" / name)
    dictionary = harness_dir / r.dictionary if r.dictionary else None

    targets = pick_targets(a.targets, r.project, a.top)
    pairs = pair_targets(binaries, seeds, targets, a.per_target)
    out = Path("results/fuzz/campaigns") / name
    if out.exists():
        shutil.rmtree(out)
    focused = run_pairs([(b, t) for b, t, _ in pairs], a.seconds, out / "focused", seeds, dictionary, a.jobs)
    control = run_pairs([(b, None) for b, _, _ in pairs], a.seconds, out / "unfocused", seeds, dictionary, a.jobs)

    meta = {"project": r.project, "src_sha": src_sha, "oss_fuzz_sha": of_sha, "date": str(date.today()),
            "seconds_per_run": a.seconds, "targets": targets,
            "pairs": [{"harness": b.name, "target": t, "seeds_touching": n} for b, t, n in pairs],
            "unpaired_targets": sorted(set(targets) - {t for _, t, _ in pairs}),
            "harnesses_built": sorted(b.name for b in binaries)}
    (out / "meta.json").write_text(json.dumps(meta, indent=2))
    fb, cb = summarize(focused), summarize(control)
    lines = [f"# Fuzz campaign: {r.project}", "",
             f"Source {src_sha[:12]}, oss-fuzz {of_sha[:12]}, {date.today()}. {len(binaries)} harnesses built; "
             f"{len(pairs)} (harness, target) pairs x {a.seconds}s per arm, {a.jobs} parallel.", "",
             "**Unreviewed. Do not report anything without Srini's go-ahead.**", "",
             f"Targets (top {a.top} reachable by forecast): {', '.join(targets)}. "
             f"No harness's seeds reach: {', '.join(meta['unpaired_targets']) or 'none'}.", "",
             f"Distinct crash buckets: focused {len(fb)}, unfocused {len(cb)}, "
             f"focused-only {len(set(fb) - set(cb))}, unfocused-only {len(set(cb) - set(fb))}.", ""]
    lines += arm_lines("Focused", focused) + arm_lines("Unfocused (control)", control)
    (out / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
