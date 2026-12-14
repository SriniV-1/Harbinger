"""Seal a forecast so nobody, including us, can quietly change it later.

Two layers:
1. A manifest with the SHA-256 of every forecast file, the code commit, and the
   exact data used (OSV export hash, each project's git HEAD).
2. An OpenTimestamps proof (`.ots`) for the manifest, anchored in Bitcoin,
   which anyone can verify with `ots verify manifest.json.ots` once the files
   are published. If the timestamp service is unreachable, the manifest says so.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from .pipeline import sha256_file


def write_manifest(folder: Path, meta: dict, files: list[str]) -> Path:
    manifest = {**meta, "files": {f: sha256_file(folder / f) for f in sorted(files)}}
    path = folder / "manifest.json"
    path.write_text(json.dumps(manifest, indent=2, sort_keys=True, default=str) + "\n")
    return path


def timestamp(path: Path) -> str:
    """Request an OpenTimestamps proof; return 'pending', 'unavailable' or 'failed: ...'."""
    if shutil.which("ots") is None:
        return "unavailable: ots client not installed"
    result = subprocess.run(["ots", "stamp", str(path)], capture_output=True, text=True, timeout=120)
    if result.returncode == 0 and Path(f"{path}.ots").exists():
        return "pending"  # becomes Bitcoin-confirmed after a few hours; `ots upgrade` completes it
    return f"failed: {(result.stderr or result.stdout).strip().splitlines()[-1:]}"


def verify_hashes(folder: Path) -> dict[str, bool]:
    """Check every file still matches the hash recorded in its manifest."""
    manifest = json.loads((folder / "manifest.json").read_text())
    return {f: sha256_file(folder / f) == h for f, h in manifest["files"].items()}
