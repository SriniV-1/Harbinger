"""Build function-level datasets for one shard of the large project list.

Usage: python scripts/build_shard.py --shard 3 --of 40 [--config configs/projects_scale.yaml] [--out shards]

Takes projects[shard::of]. For each: blobless clone, skip unless at least
min_c_share of its source files are C/C++ (decided from the file tree alone),
then build the same per-quarter function dataset and call graphs as
run_function_backtest.py. Clones are deleted after use so a CI runner's disk
stays small. Writes <out>/<shard>/<owner__repo>.pkl, .graph.pkl and a
shard_log.csv with timing, row counts and skip reasons.
"""
from __future__ import annotations

import argparse
import pickle
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from harbinger.code.inventory import BlobCache  # noqa: E402
from harbinger.code.ossfuzz import OSS_FUZZ_URL  # noqa: E402
from harbinger.code.parse import language_for  # noqa: E402
from harbinger.data.git_history import clone_or_update, is_source_file  # noqa: E402
from harbinger.pipeline import load_config, load_fix_table, quarterly_cutoffs, repo_slug  # noqa: E402
from harbinger.labels.root_cause import crash_index  # noqa: E402
from scripts.run_crash_backtest import crash_events, crash_labels  # noqa: E402
from scripts.run_function_backtest import project_dataset  # noqa: E402


def c_share(repo_dir: Path) -> tuple[float, int]:
    names = subprocess.run(["git", "-C", str(repo_dir), "ls-tree", "-r", "--name-only", "HEAD"],
                           capture_output=True, text=True, errors="replace").stdout.splitlines()
    src = [n for n in names if is_source_file(n)]
    if not src:
        return 0.0, 0
    return sum(1 for n in src if language_for(n)) / len(src), len(src)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/projects_scale.yaml")
    ap.add_argument("--shard", type=int, required=True)
    ap.add_argument("--of", type=int, required=True)
    ap.add_argument("--cache", default=".cache")
    ap.add_argument("--out", default="shards")
    ap.add_argument("--limit", type=int, default=0, help="only the first N projects of this shard (testing)")
    ap.add_argument("--keep-clones", action="store_true")
    ap.add_argument("--max-files", type=int, default=20000, help="skip trees larger than this (runner limits)")
    args = ap.parse_args()
    cfg = load_config(args.config)
    cache, out = Path(args.cache), Path(args.out) / f"{args.shard:03d}"
    out.mkdir(parents=True, exist_ok=True)
    cutoffs = quarterly_cutoffs(cfg["cutoff_start"], cfg["cutoff_end"], cfg["cutoff_step_months"])
    fix_table, _ = load_fix_table(cfg, cache)
    oss_repo = clone_or_update(OSS_FUZZ_URL, cache / "repos")
    oss_cache = BlobCache(cache / "functions" / f"{oss_repo.name}.pkl")
    oss_index: dict = {}
    osv_zip = cache / "osv" / "OSS-Fuzz.zip"
    crashes = crash_index(osv_zip) if osv_zip.exists() else {}
    urls = cfg["projects"][args.shard:: args.of]
    if args.limit:
        urls = urls[: args.limit]
    log = []
    for url in urls:
        t0 = time.time()
        slot = repo_slug(url)
        row = {"project": url, "status": "", "rows": 0, "positives": 0, "c_share": None, "secs": 0.0}
        repo_dir = None
        try:
            repo_dir = clone_or_update(url, cache / "repos")
            share, n_src = c_share(repo_dir)
            row["c_share"] = round(share, 3)
            if share < cfg.get("min_c_share", 0.5):
                row["status"] = "skipped: not mainly C/C++"
            elif n_src > args.max_files:
                row["status"] = f"skipped: {n_src} source files"
            else:
                graphs: dict = {}
                d = project_dataset(url, fix_table, cache, cutoffs, cfg["horizon_days"],
                                    oss_repo, oss_cache, oss_index, graphs)
                if crashes and len(d):  # crash-site labels need the clone's commit dates: add them here
                    ev = crash_events(url, fix_table, crashes, cache)
                    d["crash_label"] = crash_labels(d, ev, cfg["horizon_days"])
                (out / f"{slot}.pkl").write_bytes(pickle.dumps(d, protocol=pickle.HIGHEST_PROTOCOL))
                (out / f"{slot}.graph.pkl").write_bytes(pickle.dumps(graphs, protocol=pickle.HIGHEST_PROTOCOL))
                row.update(status="ok", rows=len(d), positives=int(d["label"].sum()) if len(d) else 0)
        except Exception as e:  # one bad repo must not sink the shard
            row["status"] = f"error: {type(e).__name__}: {str(e)[:200]}"
        finally:
            if repo_dir is not None and not args.keep_clones:
                shutil.rmtree(repo_dir, ignore_errors=True)
                (cache / "functions" / f"{repo_dir.name}.pkl").unlink(missing_ok=True)
                (cache / "logs" / f"{repo_dir.name}.pkl").unlink(missing_ok=True)
        row["secs"] = round(time.time() - t0, 1)
        log.append(row)
        print(row, flush=True)
    pd.DataFrame(log).to_csv(out / "shard_log.csv", index=False)


if __name__ == "__main__":
    main()
