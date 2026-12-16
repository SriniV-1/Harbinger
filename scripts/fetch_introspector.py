"""Download OSS-Fuzz Fuzz Introspector coverage for every project at every quarterly cutoff
(and 90 days before it), for the coverage-sensor features. Cached under .cache/introspector.

  python scripts/fetch_introspector.py --config configs/projects_wide.yaml --since 2023-01-01
"""
from __future__ import annotations

import argparse
import json
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from harbinger.data.introspector import fetch  # noqa: E402
from harbinger.pipeline import load_config  # noqa: E402


def oss_fuzz_names(osv_zip: Path) -> dict[str, str]:
    """GitHub repo URL (lower case, no .git) -> OSS-Fuzz project name, from OSV's OSS-Fuzz records."""
    out: dict[str, str] = {}
    z = zipfile.ZipFile(osv_zip)
    for n in z.namelist():
        d = json.loads(z.read(n))
        for a in d.get("affected", []):
            name = a.get("package", {}).get("name")
            for r in a.get("ranges", []):
                u = r.get("repo", "").lower().rstrip("/").removesuffix(".git").replace("git://", "https://")
                if name and u:
                    out.setdefault(u, name)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/projects_wide.yaml")
    ap.add_argument("--cache", type=Path, default=Path(".cache"))
    ap.add_argument("--since", default="2023-01-01")
    ap.add_argument("--jobs", type=int, default=8)
    a = ap.parse_args()
    cfg = load_config(a.config)
    names = oss_fuzz_names(a.cache / "osv" / "OSS-Fuzz.zip")
    cut = pd.date_range(a.since, cfg["cutoff_end"], freq="3MS")
    jobs = []
    for url in cfg["projects"]:
        proj = names.get(url.lower().rstrip("/"))
        if not proj:
            print("no OSS-Fuzz name for", url)
            continue
        for t in cut:
            jobs += [(proj, t), (proj, t - pd.Timedelta(days=90))]
    def go(j):
        df, day = fetch(j[0], j[1], a.cache)
        return j[0], j[1].date(), day, len(df)
    with ThreadPoolExecutor(a.jobs) as ex:
        for proj, t, day, n in ex.map(go, jobs):
            print(proj, t, day, n, flush=True)
    (a.cache / "introspector" / "names.json").write_text(json.dumps(names))


if __name__ == "__main__":
    main()
