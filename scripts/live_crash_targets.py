"""Crash-site targets on today's code.

Builds function features at today's date (labels unknown) for every project,
trains the crash-site model on all quarters whose 90-day window has closed,
and ranks today's functions. Output: results/fuzz/live_crash_targets.{md,csv}.
"""
from __future__ import annotations

import pickle
import sys
import time
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from harbinger.code.inventory import BlobCache  # noqa: E402
from harbinger.code.ossfuzz import OSS_FUZZ_URL  # noqa: E402
from harbinger.code.propagate import PROPAGATED_COLUMNS  # noqa: E402
from harbinger.code.sidecar import SidecarHarnesses  # noqa: E402
from harbinger.data.git_history import clone_or_update  # noqa: E402
from harbinger.forecast.function_features import FUNCTION_FEATURES  # noqa: E402
from harbinger.labels.root_cause import crash_index  # noqa: E402
from harbinger.pipeline import load_config, load_fix_table, repo_slug, dataset_dir  # noqa: E402
from harbinger.forecast.crash_history import CRASH_HISTORY_COLUMNS, crash_history_features  # noqa: E402
from scripts.run_crash_backtest import crash_events, crash_labels, fit_crash_model  # noqa: E402
from scripts.run_function_backtest import add_propagated, project_dataset  # noqa: E402

PER_PROJECT = 10


def main():
    cfg = load_config("configs/projects.yaml")
    cache = Path(".cache")
    horizon = cfg["horizon_days"]
    today = pd.Timestamp.now(tz="UTC").normalize()
    fix_table, _ = load_fix_table(cfg, cache)
    crashes = crash_index(cache / "osv" / "OSS-Fuzz.zip")
    oss_repo = clone_or_update(OSS_FUZZ_URL, cache / "repos")
    oss_cache = BlobCache(cache / "functions" / f"{oss_repo.name}.pkl")
    sidecars = SidecarHarnesses(cache)
    hist, live = [], []
    for url in cfg["projects"]:
        name = repo_slug(url)
        d = pickle.loads((dataset_dir(cache, "fdata") / f"{name}.pkl").read_bytes())
        ev = crash_events(url, fix_table, crashes, cache)
        if len(d):
            d["label"] = crash_labels(d, ev, horizon)
            d = pd.concat([d, crash_history_features(d, ev)], axis=1)
            hist.append(d)
        slot = cache / "flive" / f"{name}_{today.date()}.pkl"
        if slot.exists():
            n = pickle.loads(slot.read_bytes())
        else:
            t0 = time.time()
            graphs: dict = {}
            n = project_dataset(url, fix_table, cache, [today], horizon, oss_repo, oss_cache, {}, graphs, sidecars)
            slot.parent.mkdir(parents=True, exist_ok=True)
            slot.write_bytes(pickle.dumps(n, protocol=pickle.HIGHEST_PROTOCOL))
            g = dataset_dir(cache, "fgraph") / f"{name}.pkl"
            allg = pickle.loads(g.read_bytes()) if g.exists() else {}
            allg.update(graphs)
            g.write_bytes(pickle.dumps(allg, protocol=pickle.HIGHEST_PROTOCOL))
            print(f"{url}: {len(n):,} functions today ({time.time()-t0:.0f}s)", flush=True)
        if len(n):
            n = n.assign(label=0)
            live.append(pd.concat([n, crash_history_features(n, ev)], axis=1))
    features = list(FUNCTION_FEATURES) + PROPAGATED_COLUMNS + CRASH_HISTORY_COLUMNS
    data = pd.concat(add_propagated(hist, cache), ignore_index=True)
    train = data[data["cutoff"] + pd.Timedelta(days=horizon) <= today]
    model = fit_crash_model(train, features)
    now = pd.concat(add_propagated(live, cache), ignore_index=True)
    now["p_crash"] = model(now)
    top = (now.sort_values("p_crash", ascending=False).groupby("project").head(PER_PROJECT)
              [["project", "path", "name", "loc", "fuzz_reachable", "fuzz_dist", "p_crash"]])
    out = Path("results/fuzz")
    top.to_csv(out / "live_crash_targets.csv", index=False)
    lines = [f"# Live fuzz targets: likeliest next crash sites in today's code ({today.date()})", "",
             f"Crash-site model trained on {train['cutoff'].nunique()} closed quarters; top {PER_PROJECT} functions per "
             f"project out of {len(now):,}. {top['fuzz_reachable'].mean():.0%} reachable from an existing harness.", "",
             top.to_markdown(index=False, floatfmt=".4f"), ""]
    (out / "live_crash_targets.md").write_text("\n".join(lines))
    print("\n".join(lines[:4]))


if __name__ == "__main__":
    main()
