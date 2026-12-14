"""Fuzz harnesses kept in google/oss-fuzz instead of the project's own repo.

Several projects (Little-CMS, openh264, ...) have their LLVMFuzzerTestOneInput
files under `projects/<name>/` in google/oss-fuzz. Each project's
`project.yaml` names its `main_repo`, which maps an upstream URL to oss-fuzz
project names. Harnesses are read at the oss-fuzz commit before the cutoff, so
reachability never uses a harness that did not exist yet.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import yaml

from ..data.osv import normalize_repo
from .inventory import BlobCache, _git, commit_before, fetch_blobs, inventory_of_files, read_blobs
from .parse import language_for

OSS_FUZZ_URL = "https://github.com/google/oss-fuzz"


def project_index(oss_repo: Path, commit: str) -> dict[str, list[str]]:
    """normalized main_repo URL -> oss-fuzz project names, at `commit`."""
    out = _git(oss_repo, "ls-tree", commit, "projects/").decode()
    names = [line.split("\t", 1)[1].split("/", 1)[1] for line in out.splitlines() if "\t" in line]
    listing = _git(oss_repo, "ls-tree", commit, *[f"projects/{n}/project.yaml" for n in names]).decode()
    oids = {line.split("\t", 1)[1].split("/")[1]: line.split()[2] for line in listing.splitlines()}
    fetch_blobs(oss_repo, list(oids.values()))
    blobs = read_blobs(oss_repo, list(oids.values()))
    index: dict[str, list[str]] = {}
    for name, oid in oids.items():
        try:
            meta = yaml.safe_load(blobs.get(oid, b"")) or {}
        except yaml.YAMLError:
            continue
        repo = meta.get("main_repo") if isinstance(meta, dict) else None
        if isinstance(repo, str) and repo:
            index.setdefault(normalize_repo(repo), []).append(name)
    return index


def lookup(index: dict[str, list[str]], project_url: str) -> list[str]:
    """oss-fuzz project names for a repo URL.

    Exact match first; otherwise a unique match on the repository name, which
    covers organisation moves (radare/radare2 -> radareorg/radare2).
    """
    url = normalize_repo(project_url)
    if url in index:
        return index[url]
    name = url.rstrip("/").rsplit("/", 1)[-1]
    hits = [k for k in index if k.rstrip("/").rsplit("/", 1)[-1] == name]
    return index[hits[0]] if len(hits) == 1 else []


def external_harnesses(
    oss_repo: Path, project_url: str, cutoff: pd.Timestamp, cache: BlobCache,
    index: dict[str, list[str]] | None = None,
) -> pd.DataFrame:
    """Function rows for C/C++ files in the project's oss-fuzz folder(s) at `cutoff`."""
    commit = commit_before(oss_repo, cutoff)
    if not commit:
        return pd.DataFrame()
    index = index if index is not None else project_index(oss_repo, commit)
    names = lookup(index, project_url)
    rows = []
    for name in names:
        out = _git(oss_repo, "ls-tree", "-r", commit, f"projects/{name}/").decode("utf-8", "replace")
        for line in out.splitlines():
            meta, path = line.split("\t", 1)
            _mode, kind, oid = meta.split()
            if kind == "blob" and language_for(path):
                rows.append((f"oss-fuzz/{path}", oid, True))
    files = pd.DataFrame(rows, columns=["path", "blob", "is_harness_file"])
    return inventory_of_files(oss_repo, files, cache)
