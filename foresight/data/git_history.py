"""Read a project's commit history without downloading file contents.

Clones are bare and blobless (`--filter=blob:none`): we only need which files
each commit touched, when, and by whom.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pandas as pd

SOURCE_EXTENSIONS = {
    ".c", ".h", ".cc", ".cpp", ".cxx", ".hpp", ".hh", ".hxx", ".inl", ".inc",
    ".java", ".py", ".js", ".ts", ".go", ".rs", ".rb", ".php", ".m", ".mm",
    ".cs", ".kt", ".swift", ".y", ".l", ".lua",
}
EXCLUDED_DIR_PARTS = {
    "test", "tests", "testing", "fuzz", "fuzzing", "fuzzer", "fuzzers", "oss-fuzz",
    "doc", "docs", "example", "examples", "benchmark", "benchmarks", "third_party",
    "thirdparty", "3rdparty", "vendor", "external",
}

_REC, _FLD = "\x1e", "\x1f"


def is_source_file(path: str) -> bool:
    """True for production source files (not tests, fuzz harnesses, docs or vendored code)."""
    p = Path(path)
    if p.suffix.lower() not in SOURCE_EXTENSIONS:
        return False
    return not any(part.lower() in EXCLUDED_DIR_PARTS for part in p.parts[:-1])


def _git(repo_dir: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo_dir), *args],
        check=True, capture_output=True, text=True, errors="replace",
    ).stdout


def clone_or_update(url: str, cache_dir: Path) -> Path:
    """Bare, blobless clone of `url` into the cache; fetch if it already exists."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    name = url.rstrip("/").split("/")[-2] + "__" + url.rstrip("/").split("/")[-1]
    dest = cache_dir / f"{name}.git"
    if dest.exists():
        subprocess.run(["git", "-C", str(dest), "fetch", "-q", "origin"], check=False)
    else:
        subprocess.run(
            ["git", "clone", "-q", "--bare", "--filter=blob:none", url, str(dest)],
            check=True,
        )
    return dest


def commit_log(repo_dir: Path, cache_path: Path | None = None) -> pd.DataFrame:
    """One row per (commit, touched file) on the default branch, merges excluded.

    Columns: sha, ts (UTC timestamp), author, file. With `cache_path`, the log is
    stored with the HEAD it was read at; next time only `old_head..HEAD` is read
    (full re-read if history was rewritten).
    """
    head = _git(repo_dir, "rev-parse", "HEAD").strip()
    if cache_path is not None and cache_path.exists():
        old_head, old = pd.read_pickle(cache_path)
        if old_head == head:
            return old
        is_anc = subprocess.run(["git", "-C", str(repo_dir), "merge-base", "--is-ancestor", old_head, head],
                                capture_output=True).returncode == 0
        if is_anc:
            new = _read_log(repo_dir, f"{old_head}..{head}")
            df = pd.concat([new, old], ignore_index=True)
            _save_log(cache_path, head, df)
            return df
    df = _read_log(repo_dir, "HEAD")
    if cache_path is not None:
        _save_log(cache_path, head, df)
    return df


def _save_log(path: Path, head: str, df: pd.DataFrame) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.to_pickle((head, df), path)


def _read_log(repo_dir: Path, rev: str) -> pd.DataFrame:
    out = _git(
        repo_dir, "log", rev, "--no-merges", "--no-renames", "--name-only",
        f"--format={_REC}%H{_FLD}%ae{_FLD}%ct",
    )
    rows = []
    for chunk in out.split(_REC)[1:]:
        header, _, body = chunk.partition("\n")
        sha, author, ct = header.split(_FLD)
        for f in body.splitlines():
            if f.strip():
                rows.append((sha, int(ct), author.lower(), f.strip()))
    df = pd.DataFrame(rows, columns=["sha", "ct", "author", "file"])
    df["ts"] = pd.to_datetime(df["ct"], unit="s", utc=True)
    return df.drop(columns="ct")


def files_at(repo_dir: Path, when: pd.Timestamp) -> list[str]:
    """Source files present in the last commit on the default branch before `when`."""
    sha = _git(repo_dir, "rev-list", "-1", f"--before={int(when.timestamp())}", "HEAD").strip()
    if not sha:
        return []
    listing = _git(repo_dir, "ls-tree", "-r", "--name-only", sha)
    return [f for f in listing.splitlines() if is_source_file(f)]
