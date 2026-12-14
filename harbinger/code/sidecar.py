"""Fuzz harnesses kept in a separate repository ("sidecar" repos).

Some projects keep their fuzzers neither in their own tree nor in
google/oss-fuzz `projects/<name>/`, but in another repository that the oss-fuzz
Dockerfile or a submodule pulls in:

- curl: curl/curl-fuzzer
- wolfssl: wolfssl/oss-fuzz-targets. Until Nov 2026 this repo was a cryptofuzz
  fork. Cryptofuzz reaches wolfcrypt through virtual `module->OpX()` calls;
  keeping only the entry point, the executor and the wolfcrypt module makes
  each `OpX` name unique, so the name-resolved call graph can follow it
- gpac: gpac/testsuite `oss-fuzzers/` (a submodule)

Like the oss-fuzz harnesses, each sidecar is read at its last commit before the
cutoff, so reachability never uses a harness that did not exist yet.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from ..data.git_history import clone_or_update
from ..data.osv import normalize_repo
from .inventory import BlobCache, _git, commit_before, inventory_of_files
from .parse import language_for


@dataclass(frozen=True)
class Sidecar:
    url: str
    include: tuple[str, ...] = ("",)  # path prefixes to keep ("" keeps everything)
    exclude: tuple[str, ...] = ()

    def keeps(self, path: str) -> bool:
        return (
            any(path.startswith(p) for p in self.include)
            and not any(path.startswith(p) for p in self.exclude)
            and language_for(path) is not None
        )

    @property
    def name(self) -> str:
        return self.url.rstrip("/").rsplit("/", 1)[-1]


SIDECARS: dict[str, list[Sidecar]] = {
    "https://github.com/curl/curl": [Sidecar("https://github.com/curl/curl-fuzzer", exclude=("tests/",))],
    "https://github.com/wolfssl/wolfssl": [
        Sidecar("https://github.com/wolfssl/oss-fuzz-targets", include=tuple(
            pre + p for pre in ("", "cryptofuzz/")
            for p in ("entry.cpp", "executor.cpp", "executor.h", "modules/wolfcrypt/")
        ) + ("targets/", "wolf-ssl-ssh-fuzzers/"))
    ],
    "https://github.com/gpac/gpac": [Sidecar("https://github.com/gpac/testsuite", include=("oss-fuzzers/",))],
}


def sidecars_for(project_url: str) -> list[Sidecar]:
    want = normalize_repo(project_url)
    return next((v for k, v in SIDECARS.items() if normalize_repo(k) == want), [])


def sidecar_files(repo_dir: Path, sidecar: Sidecar, commit: str) -> pd.DataFrame:
    """Harness candidate files (path, blob, is_harness_file) at `commit`."""
    out = _git(repo_dir, "ls-tree", "-r", commit).decode("utf-8", "replace")
    rows = []
    for line in out.splitlines():
        meta, path = line.split("\t", 1)
        _mode, kind, oid = meta.split()
        if kind == "blob" and sidecar.keeps(path):
            rows.append((f"sidecar/{sidecar.name}/{path}", oid, True))
    return pd.DataFrame(rows, columns=["path", "blob", "is_harness_file"])


class SidecarHarnesses:
    """Clones each sidecar once and parses its harness files per cutoff."""

    def __init__(self, cache: Path):
        self.cache = cache
        self._repos: dict[str, tuple[Path, BlobCache]] = {}

    def _repo(self, sidecar: Sidecar) -> tuple[Path, BlobCache]:
        if sidecar.url not in self._repos:
            repo = clone_or_update(sidecar.url, self.cache / "repos")
            self._repos[sidecar.url] = (repo, BlobCache(self.cache / "functions" / f"{repo.name}.pkl"))
        return self._repos[sidecar.url]

    def rows(self, project_url: str, cutoff: pd.Timestamp) -> pd.DataFrame:
        frames = []
        for sc in sidecars_for(project_url):
            repo, blob_cache = self._repo(sc)
            commit = commit_before(repo, cutoff)
            if not commit:
                continue
            files = sidecar_files(repo, sc, commit)
            frames.append(inventory_of_files(repo, files, blob_cache))
        frames = [f for f in frames if len(f)]
        return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()

    def save(self) -> None:
        for _repo, blob_cache in self._repos.values():
            blob_cache.save()
