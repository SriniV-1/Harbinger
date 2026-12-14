"""Function inventory of a repository at a point in time.

For a cutoff T: take the last default-branch commit before T, list its C/C++
source blobs, batch-fetch any blobs the blobless clone lacks, and parse each
blob once (results cached by blob id, so unchanged files are free at later
cutoffs).
"""
from __future__ import annotations

import os
import io
import pickle
import subprocess
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from dataclasses import asdict
from pathlib import Path

import pandas as pd

from ..data.git_history import is_source_file
from . import parse as _parse
from .parse import PARSER_VERSION, Function, language_for, parse_functions

MAX_BLOB_BYTES = 2_000_000  # skip generated monsters (amalgamations, tables)


def _git(repo_dir: Path, *args: str, stdin: bytes | None = None) -> bytes:
    return subprocess.run(
        ["git", "-C", str(repo_dir), *args], input=stdin, capture_output=True, check=True
    ).stdout


def commit_before(repo_dir: Path, when: pd.Timestamp) -> str:
    return _git(repo_dir, "rev-list", "-1", f"--before={int(when.timestamp())}", "HEAD").decode().strip()


FUZZ_PARTS = {"fuzz", "fuzzing", "fuzzer", "fuzzers", "oss-fuzz", "fuzztest", "fuzz-targets"}


def is_harness_path(path: str) -> bool:
    """Files that may hold fuzz harnesses (entry points for reachability, never forecast targets)."""
    parts = [x.lower() for x in path.split("/")]
    return any(x in FUZZ_PARTS for x in parts[:-1]) or "fuzz" in parts[-1]


def tree_blobs(repo_dir: Path, commit: str, include_harnesses: bool = False) -> pd.DataFrame:
    """C/C++ source files at `commit`: columns path, blob, is_harness_file.

    No `-l`: asking for sizes makes a blobless clone download every blob one by one.
    """
    out = _git(repo_dir, "ls-tree", "-r", commit).decode("utf-8", "replace")
    rows = []
    for line in out.splitlines():
        meta, path = line.split("\t", 1)
        _mode, kind, oid = meta.split()
        if kind != "blob" or not language_for(path):
            continue
        if is_source_file(path):
            rows.append((path, oid, False))
        elif include_harnesses and is_harness_path(path) and not _vendored(path):
            rows.append((path, oid, True))
    return pd.DataFrame(rows, columns=["path", "blob", "is_harness_file"])


VENDOR_PARTS = {"third_party", "thirdparty", "3rdparty", "vendor", "external"}


def _vendored(path: str) -> bool:
    return any(x.lower() in VENDOR_PARTS for x in path.split("/")[:-1])


def fetch_blobs(repo_dir: Path, oids: list[str]) -> None:
    """Batch-fetch blobs into a partial clone (one round trip instead of one per blob)."""
    if not oids:
        return
    promisor = subprocess.run(["git", "-C", str(repo_dir), "config", "remote.origin.promisor"],
                              capture_output=True, text=True).stdout.strip()
    if promisor != "true":
        return  # full clone: every blob is already local
    _git(
        repo_dir, "-c", "fetch.negotiationAlgorithm=noop", "fetch", "-q", "--no-tags",
        "--no-write-fetch-head", "--recurse-submodules=no", "origin", "--stdin",
        stdin="\n".join(oids).encode() + b"\n",
    )


def read_blobs(repo_dir: Path, oids: list[str]) -> dict[str, bytes]:
    """Contents of many blobs through one `git cat-file --batch` process."""
    if not oids:
        return {}
    raw = _git(repo_dir, "cat-file", "--batch", stdin="\n".join(oids).encode() + b"\n")
    out, i = {}, 0
    while i < len(raw):
        nl = raw.index(b"\n", i)
        header = raw[i:nl].split()
        if len(header) < 3 or header[1] == b"missing":
            i = nl + 1
            continue
        size = int(header[2])
        out[header[0].decode()] = raw[nl + 1: nl + 1 + size]
        i = nl + 1 + size + 1
    return out


class _RenamingUnpickler(pickle.Unpickler):
    """Reads caches written before the package was renamed (foresight -> harbinger)."""

    def find_class(self, module: str, name: str):
        if module == "foresight" or module.startswith("foresight."):
            module = "harbinger" + module[len("foresight"):]
        return super().find_class(module, name)


class BlobCache:
    """blob id -> parsed functions, persisted per repository."""

    def __init__(self, path: Path):
        self.path = path
        self.data: dict[str, list[Function]] = {}
        if path.exists():
            stored = _RenamingUnpickler(io.BytesIO(path.read_bytes())).load()
            if isinstance(stored, dict) and stored.get("__version__") == PARSER_VERSION:
                self.data = stored["blobs"]
        self.dirty = False

    def missing(self, oids) -> list[str]:
        return [o for o in oids if o not in self.data]

    def put(self, oid: str, fns: list[Function]) -> None:
        self.data[oid] = fns
        self.dirty = True

    def save(self) -> None:
        if self.dirty:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            payload = {"__version__": PARSER_VERSION, "blobs": self.data}
            tmp.write_bytes(pickle.dumps(payload, protocol=pickle.HIGHEST_PROTOCOL))
            tmp.replace(self.path)
            self.dirty = False


def _parse_one(args: tuple[bytes, str]) -> list[Function]:
    return parse_functions(*args)


def function_inventory(
    repo_dir: Path, commit: str, cache: BlobCache, batch: int = 2000, workers: int | None = None,
    include_harnesses: bool = False,
) -> pd.DataFrame:
    """One row per function definition in the C/C++ sources at `commit`.

    With include_harnesses, fuzz-harness files are added with is_harness_file=True.
    """
    return inventory_of_files(repo_dir, tree_blobs(repo_dir, commit, include_harnesses), cache, batch, workers)


def inventory_of_files(
    repo_dir: Path, files: pd.DataFrame, cache: BlobCache, batch: int = 2000, workers: int | None = None
) -> pd.DataFrame:
    """Parse the listed blobs (columns path, blob, is_harness_file) into function rows."""
    if files.empty:
        return pd.DataFrame()
    todo = files[files["blob"].isin(cache.missing(files["blob"].unique()))].drop_duplicates("blob")
    for i in range(0, len(todo), batch):
        chunk = todo.iloc[i: i + batch]
        oids = chunk["blob"].tolist()
        fetch_blobs(repo_dir, oids)
        blobs = read_blobs(repo_dir, oids)
        jobs = [(oid, path) for path, oid in zip(chunk["path"], chunk["blob"])
                if oid in blobs and len(blobs[oid]) <= MAX_BLOB_BYTES]
        for path, oid in zip(chunk["path"], chunk["blob"]):
            if oid in blobs and len(blobs[oid]) > MAX_BLOB_BYTES:
                cache.put(oid, [])
        workers = workers or min(4, os.cpu_count() or 1)
        if workers > 1 and len(jobs) > 8:
            # the C++ engine releases the GIL while parsing, so threads avoid process start-up and pickling
            engine = _parse._engine is not None and _parse.USE_ENGINE["on"]
            pool_cls = ThreadPoolExecutor if engine else ProcessPoolExecutor
            with pool_cls(workers) as pool:
                parsed = pool.map(_parse_one, [(blobs[o], p) for o, p in jobs], chunksize=8)
                for (oid, _), fns in zip(jobs, parsed):
                    cache.put(oid, fns)
        else:
            for oid, path in jobs:
                cache.put(oid, parse_functions(blobs[oid], path))
    cache.save()
    rows = []
    for path, oid, harness in zip(files["path"], files["blob"], files["is_harness_file"]):
        for f in cache.data.get(oid, []):
            d = asdict(f)
            d["path"], d["blob"], d["is_harness_file"] = path, oid, harness
            rows.append(d)
    return pd.DataFrame(rows)
