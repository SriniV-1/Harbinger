"""Shared data pipeline: config -> OSV fixes -> per-project history and features."""

from __future__ import annotations

import hashlib
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import pandas as pd
import yaml

from .data.git_history import clone_or_update, commit_log, files_at, is_source_file
from .forecast.candidates import filter_candidates
from .data.osv import download_ecosystem, load_fixes, normalize_repo
from .forecast.features import build_features


@dataclass
class Project:
    name: str
    url: str
    repo_dir: Path
    log: pd.DataFrame     # sha, ts, author, file
    fixes: pd.DataFrame   # sha, fix_ts, known_ts, file (source files only)
    head: str             # commit the history was read at
    osv_fixes: int
    matched_fixes: int


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def load_config(path: str | Path) -> dict:
    """Read a project config. Its `languages:` list (default C and C++) sets which source files
    are parsed into functions, for every script that loads the config."""
    cfg = yaml.safe_load(Path(path).read_text())
    from .code.parse import enable_languages
    enable_languages(cfg.get("languages", ["c", "cpp"]))
    return cfg


def load_fix_table(cfg: dict, cache: Path, refresh: bool = False) -> tuple[pd.DataFrame, Path]:
    """All OSV fix commits for the configured ecosystem(s), with publish dates.

    `ecosystems: [OSS-Fuzz, GIT]` combines feeds; a commit listed by several
    records keeps its earliest publication date. Returns the first feed's zip
    path (manifests hash every zip under cache/osv separately).
    """
    names = cfg.get("ecosystems") or [cfg["ecosystem"]]
    frames, first = [], None
    for eco in names:
        zip_path = cache / "osv" / f"{eco}.zip"
        if refresh and zip_path.exists():
            zip_path.unlink()
        zip_path = download_ecosystem(eco, cache / "osv")
        first = first or zip_path
        frames.append(pd.DataFrame([r.__dict__ for r in load_fixes(zip_path, eco)]))
    df = pd.concat(frames, ignore_index=True)
    df["published"] = pd.to_datetime(df["published"], utc=True, format="ISO8601")
    df = (df.sort_values("published")
            .drop_duplicates(["repo", "commit", "vuln_id"])
            .reset_index(drop=True))
    return df, first


MAX_FIX_FILES = 20  # fix commits touching more source files are bulk updates (vendored libs, reformatting)


def dataset_dir(cache: Path, kind: str) -> Path:
    """cache/<kind> ('fdata', 'fgraph') for the default C/C++ benchmark; cache/<kind>_<languages>
    when a config turned on other languages, so the same repo can have one dataset per setting."""
    from .code.parse import ENABLED
    langs = sorted(ENABLED - {"tsx"})
    return Path(cache) / (kind if set(langs) == {"c", "cpp"} else f"{kind}_{'-'.join(langs)}")


def project_name(url: str) -> str:
    """'owner/repo' for any host (last two path parts): github.com/curl/curl -> curl/curl,
    gitlab.com/wireshark/wireshark -> wireshark/wireshark."""
    parts = url.rstrip("/").removesuffix(".git").split("/")
    return "/".join(parts[-2:])


def repo_slug(url: str) -> str:
    """File-name form of project_name ('owner__repo'), the same name the clone cache uses."""
    return project_name(url).replace("/", "__")


def drop_bulk_fixes(fixes: pd.DataFrame, max_files: int = MAX_FIX_FILES) -> pd.DataFrame:
    """Remove fix commits that touch more than `max_files` source files.

    0.7% of fix commits (6 of 821 in the 24-project set) touch 23-133 files each,
    e.g. a vendored-library bump, and would contribute 395 file labels, about a
    quarter of all labels. They say nothing about where the bug was.
    """
    sizes = fixes.groupby("sha")["file"].transform("size")
    return fixes[sizes <= max_files].reset_index(drop=True)


def load_project(url: str, fix_table: pd.DataFrame, cache: Path, max_fix_files: int = MAX_FIX_FILES) -> Project:
    repo_dir = clone_or_update(url, cache / "repos")
    log = commit_log(repo_dir, cache / "logs" / f"{repo_dir.name}.pkl")
    src = log[log["file"].map(is_source_file)]
    osv = fix_table[fix_table["repo"] == normalize_repo(url)]
    matched = osv.merge(src, left_on="commit", right_on="sha", how="inner")
    fixes = (
        matched.assign(fix_ts=matched["ts"], known_ts=matched[["ts", "published"]].max(axis=1))
        .groupby(["sha", "file"], as_index=False)
        .agg(fix_ts=("fix_ts", "min"), known_ts=("known_ts", "min"))
    )
    fixes = drop_bulk_fixes(fixes, max_fix_files)
    head = log["sha"].iloc[0] if len(log) else ""
    return Project(
        name=project_name(url), url=url, repo_dir=repo_dir, log=log, fixes=fixes,
        head=head, osv_fixes=osv["commit"].nunique(), matched_fixes=matched["commit"].nunique(),
    )


def load_projects(cfg: dict, fix_table: pd.DataFrame, cache: Path, workers: int = 4) -> list[Project]:
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(lambda u: load_project(u, fix_table, cache), cfg["projects"]))


def features_for(projects: list[Project], cutoffs: list[pd.Timestamp], horizon: int) -> pd.DataFrame:
    """Feature rows for every project at every cutoff."""
    frames = []
    for p in projects:
        for t in cutoffs:
            f = build_features(p.log, p.fixes, filter_candidates(files_at(p.repo_dir, t), p.fixes, t), t, horizon)
            if not f.empty:
                frames.append(f.assign(project=p.name, cutoff=t))
    return pd.concat(frames, ignore_index=True)


def forecast_only_cutoffs(cfg: dict) -> list[pd.Timestamp]:
    """Cutoffs after `cutoff_end` up to `forecast_until` (config): quarters whose label window has
    not closed yet. Walk-forward still forecasts them (training only ever uses cutoffs whose window
    closed before the forecast date), so later bugs get a forecast made before their fix, but they
    are left out of every evaluation metric, whose labels would be incomplete."""
    until = cfg.get("forecast_until")
    if not until:
        return []
    step = cfg.get("cutoff_step_months", 3)
    later = quarterly_cutoffs(cfg["cutoff_end"], until, step)
    end = pd.Timestamp(cfg["cutoff_end"], tz="UTC")
    return [t for t in later if t > end]


def evaluated(preds: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """The forecasts whose label window has closed (cutoff <= cutoff_end): the ones metrics may use."""
    return preds[preds["cutoff"] <= pd.Timestamp(cfg["cutoff_end"], tz="UTC")]


def quarterly_cutoffs(start: str, end: pd.Timestamp | str, step_months: int = 3) -> list[pd.Timestamp]:
    end = pd.Timestamp(end)
    if end.tzinfo is not None:
        end = end.tz_convert("UTC").tz_localize(None)
    return list(pd.date_range(start, end, freq=f"{step_months}MS", tz="UTC"))
