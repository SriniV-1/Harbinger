"""Load security-fix events from OSV.dev bulk exports.

Each OSV record can name the git commit that fixed it. We keep one row per
(vulnerability, repository, fix commit), plus the date the record was
published, which is when the fix became *known* to be a security fix.
"""

from __future__ import annotations

import json
import re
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


_FIX_URL = re.compile(r"^https?://(github\.com|gitlab\.com)/([^/\s]+)/([^/\s]+?)(?:/-)?/(?:commit|pull/\d+/commits)/([0-9a-fA-F]{40})\b")

# Package feeds (PyPI, crates.io, Go, npm, Maven, ...) rarely carry GIT ranges; their GitHub
# advisories name the fixing commit as a FIX reference instead.
REFERENCE_ECOSYSTEMS = {"PyPI", "crates.io", "Go", "npm", "Maven", "RubyGems", "Packagist", "NuGet", "Pub",
                        "Hex", "SwiftURL"}


def fix_references(record: dict) -> list[tuple[str, str]]:
    """(repo, full commit sha) for each FIX reference URL of the form host/owner/repo/commit/<sha>."""
    out = []
    for ref in record.get("references", []):
        if ref.get("type") not in {"FIX", "WEB"}:  # GitHub advisories file fixing commits as WEB links
            continue
        m = _FIX_URL.match(ref.get("url", ""))
        if m:
            host, owner, repo, sha = m.groups()
            out.append((normalize_repo(f"https://{host}/{owner}/{repo}"), sha.lower()))
    return out


def load_fixes(zip_path: Path, ecosystem: str, use_references: bool | None = None) -> list[FixRecord]:
    """Parse every record in an OSV zip and return its git fix commits. For package ecosystems
    (or use_references=True), records without a GIT range fall back to FIX commit references."""
    if use_references is None:
        use_references = ecosystem in REFERENCE_ECOSYSTEMS
    fixes: list[FixRecord] = []
    with zipfile.ZipFile(zip_path) as zf:
        for name in zf.namelist():
            if not name.endswith(".json"):
                continue
            record = json.loads(zf.read(name))
            published = record.get("published", "")
            n_before = len(fixes)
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
            if use_references and len(fixes) == n_before:
                for repo, commit in dict.fromkeys(fix_references(record)):
                    fixes.append(FixRecord(record["id"], repo, commit, published, ecosystem))
    return fixes
