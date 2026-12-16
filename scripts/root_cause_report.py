"""How often is the crash site the patch site? Automatic statistics over OSS-Fuzz fixes,
plus review packets for fixes where the two disagree or the patch touches many functions.

Usage: python scripts/root_cause_report.py [--packets 40]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from harbinger.code.fix_map import map_fixes  # noqa: E402
from harbinger.code.inventory import BlobCache  # noqa: E402
from harbinger.data.git_history import clone_or_update  # noqa: E402
from harbinger.data.osv import normalize_repo  # noqa: E402
from harbinger.labels.root_cause import agreement, crash_index, diff_by_function  # noqa: E402
from harbinger.pipeline import load_config, load_fix_table, project_name  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/projects.yaml")
    ap.add_argument("--cache", default=".cache")
    ap.add_argument("--packets", type=int, default=40)
    ap.add_argument("--out", default="results/labels")
    args = ap.parse_args()
    cfg = load_config(args.config)
    cache, out = Path(args.cache), Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    fix_table, _ = load_fix_table(cfg, cache)
    crashes = crash_index(cache / "osv" / "OSS-Fuzz.zip")
    frames = []
    for url in cfg["projects"]:
        repo = clone_or_update(url, cache / "repos")
        fx = fix_table[(fix_table["repo"] == normalize_repo(url)) & fix_table["vuln_id"].str.startswith("OSV-")]
        if fx.empty:
            continue
        fm = map_fixes(repo, fx["commit"].unique().tolist(), BlobCache(cache / "functions" / f"{repo.name}.pkl"))
        a = agreement(fm, fx, crashes)
        if len(a):
            frames.append(a.assign(project=project_name(url), repo_dir=str(repo)))
            print(f"{url}: {len(a)} fixes with crash state", flush=True)
    a = pd.concat(frames, ignore_index=True)
    a.drop(columns=["repo_dir"]).to_pickle(out / "agreement.pkl")
    n = len(a)
    multi = a["n_patched"] > 1
    summary = pd.DataFrame({
        "share": {
            "a crash-state frame is among the patched functions": a["crash_frame_patched"].mean(),
            "the top crash frame is patched": a["top_frame_patched"].mean(),
            "no crash frame is patched (bug fixed away from the crash)": 1 - a["crash_frame_patched"].mean(),
            "patch touches more than one function": multi.mean(),
            "  ... and a crash frame singles one out": (multi & a["crash_frame_patched"]).mean(),
        }})
    by_type = (a.assign(kind=a["crash_type"].str.split().str[0])
                .groupby("kind").agg(fixes=("sha", "size"), crash_frame_patched=("crash_frame_patched", "mean"))
                .sort_values("fixes", ascending=False).head(12))
    lines = ["# Crash site vs patch site (OSS-Fuzz fixes in the 24-project set)", "",
             f"{n} (vulnerability, fix commit) pairs with a sanitizer crash state and a mapped patch, "
             f"{a['project'].nunique()} projects.", "",
             summary.to_markdown(floatfmt=".3f"), "", "## By crash type", "",
             by_type.to_markdown(floatfmt=".3f"), "",
             "Labels: when exactly one patched function is a crash frame, it is an automatic root-cause label. "
             "Everything else goes to review (`results/labels/packets/`).", ""]
    (out / "crash_vs_patch.md").write_text("\n".join(lines))
    print("\n".join(lines))
    # review packets: the ambiguous cases
    amb = a[~a["crash_frame_patched"] | (multi & (a["frames"].map(len) > 0))].copy()
    amb = amb[~(amb["crash_frame_patched"] & (amb["n_patched"] == 1))]
    pk = out / "packets"
    pk.mkdir(exist_ok=True)
    for r in amb.sample(min(args.packets, len(amb)), random_state=0).itertuples():
        body = [f"# {r.vuln_id} ({r.project})", "", f"commit {r.sha}", f"crash: {r.crash_type}",
                f"frames: {' <- '.join(r.frames)}", f"patched: {', '.join(r.patched)}", "", "```diff",
                diff_by_function(Path(r.repo_dir), r.sha, 120), "```", ""]
        (pk / f"{r.vuln_id}.md").write_text("\n".join(body))


if __name__ == "__main__":
    main()
