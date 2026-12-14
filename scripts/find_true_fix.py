"""For fix commits that don't touch any crash frame, look for the commit that does.

Two places to look: other commits OSV lists for the same vulnerability (siblings),
and the commits just before the listed one on the first-parent line (ClusterFuzz
bisects fixes to a range; OSV records its end). A candidate is a commit whose
diff hunks name one of the crash frames.

Usage: python scripts/find_true_fix.py [--sample 60] [--depth 30]
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from harbinger.code.graph import short_name  # noqa: E402
from harbinger.data.functions import fix_functions  # noqa: E402


def repo_of(project: str) -> Path:
    return Path(".cache/repos") / (project.replace("/", "__") + ".git")


def nearby_fix(repo: Path, sha: str, frames: set[str], depth: int,
               offset: int = 0) -> tuple[int, str, list[str]] | None:
    """First commit among the `depth` commits before `sha` (skipping `offset` more) that names a crash frame.
    offset > 0 is the chance control: same search, in an unrelated stretch of history."""
    near = subprocess.run(["git", "-C", str(repo), "rev-list", "--first-parent", "-n", str(offset + depth + 1), sha],
                          capture_output=True, text=True).stdout.split()
    for i, c in enumerate(near[1 + offset:], start=1 + offset):
        names = {short_name(n) for _, n in fix_functions(repo, c)}
        if names & frames:
            return i, c, sorted(names & frames)
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--agreement", default="results/labels/agreement.pkl")
    ap.add_argument("--sample", type=int, default=60)
    ap.add_argument("--depth", type=int, default=30)
    ap.add_argument("--offset", type=int, default=0, help="chance control: search further back")
    ap.add_argument("--out", default="results/labels/true_fix_candidates.csv")
    args = ap.parse_args()
    a = pd.read_pickle(args.agreement)
    sib = a.groupby("vuln_id")["crash_frame_patched"].any()
    miss = a[~a["crash_frame_patched"]].copy()
    miss["sibling_fix"] = miss["vuln_id"].map(sib)
    todo = miss[~miss["sibling_fix"]].sample(min(args.sample, (~miss["sibling_fix"]).sum()), random_state=0)
    rows = []
    for r in todo.itertuples():
        hit = nearby_fix(repo_of(r.project), r.sha, {f for f in r.frames if f}, args.depth, args.offset)
        rows.append({"vuln_id": r.vuln_id, "project": r.project, "listed_sha": r.sha,
                     "candidate_sha": hit[1] if hit else "", "commits_before": hit[0] if hit else -1,
                     "frames_touched": ";".join(hit[2]) if hit else ""})
        print(rows[-1], flush=True)
    out = pd.DataFrame(rows)
    out.to_csv(args.out, index=False)
    found = (out["candidate_sha"] != "").mean() if len(out) else 0
    print(f"pairs not touching a crash frame: {len(miss)} of {len(a)}; a sibling commit of the same vuln does: "
          f"{int(miss['sibling_fix'].sum())}; of {len(out)} sampled others, a commit within {args.depth} before "
          f"touches a crash frame: {found:.1%}")


if __name__ == "__main__":
    main()
