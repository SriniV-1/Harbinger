"""Forecast-guided fuzzing campaign for one project.

  python scripts/fuzz_campaign.py --recipe configs/fuzz/lcms.yaml \
      --targets results/fuzz/live_crash_targets.csv --seconds 300 --top 5

Fetches the project at HEAD and its OSS-Fuzz harness sources, builds them with
ASan+UBSan via harbinger.fuzz.rig, spends --seconds per (harness, forecast
target) with -focus_function, and writes results/fuzz/campaigns/<project>/
summary.md with deduplicated crash buckets.

Crashes are only written to disk. Nothing is reported to any project: a human
(Srini) reviews every bucket and decides whether and how to disclose.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from datetime import date
from pathlib import Path

import pandas as pd

from harbinger.fuzz.rig import Recipe, build, run_campaign, summarize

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


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--recipe", required=True, type=Path)
    ap.add_argument("--targets", type=Path, default=Path("results/fuzz/live_crash_targets.csv"))
    ap.add_argument("--seconds", type=int, default=300)
    ap.add_argument("--top", type=int, default=5)
    ap.add_argument("--work", type=Path, default=Path(".cache/fuzzwork"))
    ap.add_argument("--unfocused", action="store_true", help="control arm: same budget, no -focus_function")
    a = ap.parse_args()

    r = Recipe.load(a.recipe)
    name = r.project.split("/")[-1]
    src_sha = shallow_clone(r.repo, a.work / "src" / name)
    of_sha = shallow_clone(OSS_FUZZ, a.work / "oss-fuzz", sparse=f"projects/{r.oss_fuzz_project}")
    harness_dir = a.work / "oss-fuzz" / "projects" / r.oss_fuzz_project
    binaries = build(r, a.work / "src" / name, harness_dir, a.work / "build" / name)
    if not binaries:
        raise SystemExit("build produced no harness binaries")

    targets = pick_targets(a.targets, r.project, a.top)
    arm = "unfocused" if a.unfocused else "focused"
    focus = [None] * len(targets) if a.unfocused else targets
    out = Path("results/fuzz/campaigns") / name / arm
    if out.exists():
        shutil.rmtree(out)
    dictionary = harness_dir / r.dictionary if r.dictionary else None
    records = []
    for t in focus:
        records += run_campaign(binaries, [t] if t else [""], a.seconds, out, dictionary)
    buckets = summarize(records)

    meta = {"project": r.project, "src_sha": src_sha, "oss_fuzz_sha": of_sha, "date": str(date.today()),
            "arm": arm, "seconds_per_run": a.seconds, "targets": targets,
            "harnesses": [b.name for b in binaries], "runs": len(records),
            "focus_set": sum(bool(x["focus_found"]) for x in records)}
    (out / "meta.json").write_text(json.dumps(meta, indent=2))
    lines = [f"# Fuzz campaign: {r.project} ({arm})", "",
             f"Source {src_sha[:12]}, oss-fuzz {of_sha[:12]}, {len(records)} runs x {a.seconds}s, "
             f"focus resolved in {meta['focus_set']} runs.", "",
             "Unreviewed. Do not report anything without Srini's go-ahead.", "",
             f"## Crash buckets ({len(buckets)})", ""]
    for key, where in buckets.items():
        lines.append(f"- `{key}` seen in {len(where)} runs: {', '.join(where[:5])}")
    (out / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
