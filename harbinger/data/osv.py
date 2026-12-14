"""Load security-fix events from OSV.dev bulk exports.

Each OSV record can name the git commit that fixed it. We keep one row per
(vulnerability, repository, fix commit), plus the date the record was
published, which is when the fix became *known* to be a security fix.
"""

from __future__ import annotations

import json
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path

OSV_BUCKET = "https://osv-vulnerabilities.storage.googleapis.com"


@dataclass(frozen=True)
class FixRecord:
    vuln_id: str
    repo: str  # normalized repository URL
    commit: str
    published: str  # ISO timestamp from the OSV record
    ecosystem: str


def normalize_repo(url: str) -> str:
    """Make repository URLs comparable: lowercase host, no .git, no trailing slash."""
    url = url.strip().rstrip("/")
    if url.endswith(".git"):
        url = url[: -len(".git")]
    if url.startswith("git://"):
        url = "https://" + url[len("git://"):]
    return url.lower()


def download_ecosystem(ecosystem: str, dest_dir: Path) -> Path:
    """Download one ecosystem's all.zip from the OSV bucket (cached)."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    out = dest_dir / f"{ecosystem}.zip"
    if not out.exists():
        urllib.request.urlretrieve(f"{OSV_BUCKET}/{ecosystem}/all.zip", out)
    return out


def load_fixes(zip_path: Path, ecosystem: str) -> list[FixRecord]:
    """Parse every record in an OSV zip and return its git fix commits."""
    fixes: list[FixRecord] = []
    with zipfile.ZipFile(zip_path) as zf:
        for name in zf.namelist():
            if not name.endswith(".json"):
                continue
            record = json.loads(zf.read(name))
            published = record.get("published", "")
            for affected in record.get("affected", []):
                for rng in affected.get("ranges", []):
                    if rng.get("type") != "GIT" or not rng.get("repo"):
                        continue
                    repo = normalize_repo(rng["repo"])
                    for event in rng.get("events", []):
                        commit = event.get("fixed")
                        if commit:
                            fixes.append(
                                FixRecord(record["id"], repo, commit, published, ecosystem)
                            )
    return fixes
