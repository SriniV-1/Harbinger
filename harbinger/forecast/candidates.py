"""Candidate filter: which files are worth forecasting at a cutoff.

A project's security fixes land in a few languages (for OSS-Fuzz, almost always
C/C++). Build scripts, release tooling and bindings in other languages share the
repo but have never had a fix, and ranking them wastes the top of the list.

Rule, per project and cutoff, using only fixes known before the cutoff:
keep files whose extension appears among past fixed files. With no known
fixes yet, fall back to C-family extensions.
"""
from __future__ import annotations

from pathlib import PurePosixPath

import pandas as pd

C_FAMILY = {".c", ".h", ".cc", ".cpp", ".cxx", ".hh", ".hpp", ".hxx", ".inc", ".ipp"}
HEADER_PAIRS = {".c": {".h"}, ".cc": {".h", ".hh"}, ".cpp": {".h", ".hpp"}, ".cxx": {".h", ".hxx"}}


def ext(path: str) -> str:
    return PurePosixPath(path).suffix.lower()


def allowed_extensions(fixes: pd.DataFrame, cutoff: pd.Timestamp) -> set[str]:
    """Extensions of files fixed before `cutoff` (by known_ts), plus paired headers."""
    known = fixes[(fixes["known_ts"] < cutoff) & (fixes["fix_ts"] < cutoff)]
    exts = {ext(f) for f in known["file"]} - {""}
    if not exts:
        return set(C_FAMILY)
    for e in list(exts):
        exts |= HEADER_PAIRS.get(e, set())
    return exts


def filter_candidates(files_t: list[str], fixes: pd.DataFrame, cutoff: pd.Timestamp) -> list[str]:
    keep = allowed_extensions(fixes, cutoff)
    return [f for f in files_t if ext(f) in keep]
