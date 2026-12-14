"""Map security-fix commits to the exact functions they changed.

For each fix commit, read the -U0 diff against its first parent, parse the
pre-fix and post-fix blobs with the same tree-sitter parser as the inventory,
and mark every function whose line span overlaps a changed line. The pre-fix
side is the vulnerable code; the post-fix side catches lines added inside an
existing function. Far more reliable than git's hunk-header heuristic, which
misses most of header-heavy C++ (harfbuzz: 17 of 86 fixes resolved).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from .inventory import BlobCache, _git, fetch_blobs, read_blobs
from .parse import language_for, parse_functions

_HUNK = re.compile(rb"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", re.MULTILINE)
NULL = "0" * 40


@dataclass
class FileChange:
    path: str
    old_blob: str
    new_blob: str
    old_lines: set[int] = field(default_factory=set)
    new_lines: set[int] = field(default_factory=set)
    old_points: set[int] = field(default_factory=set)   # insertion after line N (no old line changed)
    new_points: set[int] = field(default_factory=set)   # deletion after line N (no new line changed)




def commit_changes(repo_dir: Path, sha: str) -> list[FileChange]:
    """C/C++ files changed by `sha` (vs first parent) with changed line numbers on each side."""
    raw = _git(repo_dir, "diff-tree", "-r", "--no-commit-id", "-M", "--first-parent", "--root", sha).decode()
    changes: dict[str, FileChange] = {}
    for line in raw.splitlines():
        if not line.startswith(":"):
            continue
        meta, *paths = line.split("\t")
        _om, _nm, old, new, _status = meta[1:].split()
        path = paths[-1]
        if language_for(path):
            changes[path] = FileChange(path, old, new)
    if not changes:
        return []
    return list(changes.values())


def _hunks(repo_dir: Path, sha: str, change: FileChange) -> None:
    if change.old_blob == NULL or change.new_blob == NULL:
        return
    diff = _git(repo_dir, "diff", "-U0", "--no-color", "--no-ext-diff", change.old_blob, change.new_blob)
    for m in _HUNK.finditer(diff):
        os_, oc, ns, nc = m.group(1), m.group(2), m.group(3), m.group(4)
        for start, count, lines, points in (
            (int(os_), int(oc) if oc is not None else 1, change.old_lines, change.old_points),
            (int(ns), int(nc) if nc is not None else 1, change.new_lines, change.new_points),
        ):
            if count:
                lines.update(range(start, start + count))
            else:
                points.add(start)


def _touched(fns, lines: set[int], points: set[int]) -> set[str]:
    """Functions containing a changed line, or with an insertion strictly inside them."""
    return {
        f.name for f in fns
        if any(f.start <= ln <= f.end for ln in lines) or any(f.start <= pt < f.end for pt in points)
    }


def map_fixes(repo_dir: Path, shas: list[str], cache: BlobCache) -> pd.DataFrame:
    """Rows (sha, path, name, side) for every function a fix commit changed.

    side is 'old' (in the vulnerable version), 'new' (only in the fixed version),
    or 'both'.
    """
    per_commit = {s: commit_changes(repo_dir, s) for s in shas}
    oids = sorted({b for chs in per_commit.values() for c in chs for b in (c.old_blob, c.new_blob) if b != NULL})
    missing = cache.missing(oids)
    fetch_blobs(repo_dir, missing)
    blobs = read_blobs(repo_dir, missing)
    paths = {b: c.path for chs in per_commit.values() for c in chs for b in (c.old_blob, c.new_blob)}
    for oid, data in blobs.items():
        cache.put(oid, parse_functions(data, paths[oid]))
    cache.save()
    rows = []
    for sha, chs in per_commit.items():
        for c in chs:
            _hunks(repo_dir, sha, c)
            old = _touched(cache.data.get(c.old_blob, []), c.old_lines, c.old_points)
            new = _touched(cache.data.get(c.new_blob, []), c.new_lines, c.new_points)
            for name in old | new:
                side = "both" if name in old and name in new else ("old" if name in old else "new")
                rows.append((sha, c.path, name, side))
    return pd.DataFrame(rows, columns=["sha", "path", "name", "side"])
