"""Root-cause labels: where was the bug, as opposed to what the patch touched?

A fix commit often edits several functions (the buggy one, its callers, a new
helper, a test). Training on "every function the patch touched" teaches the
model the patch's footprint, not the bug. OSS-Fuzz records add a second signal:
the crash state (top stack frames) at the moment the sanitizer fired.

This module builds a review packet per fix (crash type, crash frames, patched
functions with their diff hunks) and computes automatic agreement statistics.
Reviewed labels live in `data/root_cause_labels.csv`, one row per (vuln, commit),
with the function judged to hold the defect, a confidence and a one-line reason.
"""
from __future__ import annotations

import json
import re
import subprocess
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from ..code.graph import short_name
from ..data.osv import normalize_repo

CRASH_TYPE = re.compile(r"Crash type:\s*(.+)")
LABEL_COLUMNS = ["vuln_id", "sha", "project", "root_path", "root_function", "relation",
                 "confidence", "reason", "reviewer"]
RELATIONS = ("crash_frame", "patched_not_crash", "caller_of_crash", "elsewhere", "wrong_commit")


@dataclass
class CrashInfo:
    vuln_id: str
    crash_type: str
    frames: list[str] = field(default_factory=list)


def parse_crash(details: str) -> tuple[str, list[str]]:
    """Crash type and crash-state frames from an OSS-Fuzz OSV `details` string."""
    m = CRASH_TYPE.search(details or "")
    ctype = m.group(1).strip() if m else ""
    frames: list[str] = []
    lines = (details or "").splitlines()
    for i, line in enumerate(lines):
        if line.strip().startswith("Crash state:"):
            for f in lines[i + 1:]:
                f = f.strip()
                if not f or f.startswith("```"):
                    break
                frames.append(f)
            break
    return ctype, frames


def crash_index(zip_path: Path) -> dict[str, CrashInfo]:
    out: dict[str, CrashInfo] = {}
    with zipfile.ZipFile(zip_path) as zf:
        for name in zf.namelist():
            if not name.endswith(".json"):
                continue
            rec = json.loads(zf.read(name))
            ctype, frames = parse_crash(rec.get("details", ""))
            if frames:
                out[rec["id"]] = CrashInfo(rec["id"], ctype, frames)
    return out


def frame_function(frame: str) -> str:
    """Bare function name from a crash frame ('ns::Cls::fn' or 'fn' or 'fn.cold')."""
    f = frame.split("(")[0].strip()
    f = re.sub(r"\.(cold|part|isra|constprop)\.?\d*$", "", f)
    return short_name(f)


def agreement(fix_map: pd.DataFrame, fixes: pd.DataFrame, crashes: dict[str, CrashInfo]) -> pd.DataFrame:
    """Per (vuln, sha): patched functions, crash frames, and whether they overlap.

    fix_map: (sha, path, name, side) from code.fix_map.map_fixes.
    fixes: OSV rows with vuln_id and commit.
    """
    rows = []
    by_sha = {s: g for s, g in fix_map.groupby("sha")}
    for r in fixes.itertuples():
        info = crashes.get(r.vuln_id)
        g = by_sha.get(r.commit)
        if info is None or g is None:
            continue
        patched = sorted({short_name(n) for n in g["name"]})
        frames = [frame_function(f) for f in info.frames]
        hit = [f for f in frames if f in patched]
        rows.append({"vuln_id": r.vuln_id, "sha": r.commit, "crash_type": info.crash_type,
                     "frames": frames, "patched": patched, "n_patched": len(patched),
                     "crash_frame_patched": bool(hit), "top_frame_patched": bool(frames) and frames[0] in patched,
                     "first_patched_frame": hit[0] if hit else ""})
    return pd.DataFrame(rows)


def diff_by_function(repo_dir: Path, sha: str, max_lines: int = 60) -> str:
    """The commit's C/C++ diff, trimmed, for a reviewer to read."""
    out = subprocess.run(["git", "-C", str(repo_dir), "show", "--format=%s%n%n%b", "-U3", sha, "--",
                          "*.c", "*.h", "*.cc", "*.cpp", "*.cxx", "*.hpp", "*.hh"],
                         capture_output=True, text=True, errors="replace").stdout
    lines = out.splitlines()
    return "\n".join(lines[:max_lines]) + ("\n... (truncated)" if len(lines) > max_lines else "")


def load_labels(path: Path) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame(columns=LABEL_COLUMNS)
    df = pd.read_csv(path)
    missing = set(LABEL_COLUMNS) - set(df.columns)
    if missing:
        raise ValueError(f"label file lacks columns {sorted(missing)}")
    bad = set(df["relation"]) - set(RELATIONS)
    if bad:
        raise ValueError(f"unknown relation values {sorted(bad)}")
    return df


__all__ = ["CrashInfo", "parse_crash", "crash_index", "frame_function", "agreement", "diff_by_function",
           "load_labels", "LABEL_COLUMNS", "RELATIONS", "normalize_repo"]
