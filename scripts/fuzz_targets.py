"""Fuzz target list: functions most likely to be the next crash site, per project.

Trains the crash-site model on every quarter whose 90-day window has closed by
the newest forecast date, then ranks that date's functions. Reachable targets
go to focused fuzzing of existing harnesses; unreachable ones need new harnesses.
"""
from __future__ import annotations

import pickle
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from harbinger.code.propagate import PROPAGATED_COLUMNS  # noqa: E402
from harbinger.forecast.function_features import FUNCTION_FEATURES  # noqa: E402
from harbinger.labels.root_cause import crash_index  # noqa: E402
from harbinger.pipeline import load_config, load_fix_table, repo_slug, dataset_dir  # noqa: E402
from harbinger.forecast.crash_history import CRASH_HISTORY_COLUMNS, crash_history_features  # noqa: E402
from scripts.run_crash_backtest import crash_events, crash_labels, fit_crash_model  # noqa: E402
from scripts.run_function_backtest import add_propagated  # noqa: E402

PER_PROJECT = 10


def main():
    cfg = load_config("configs/projects.yaml")
    cache = Path(".cache")
    horizon = cfg["horizon_days"]
    fix_table, _ = load_fix_table(cfg, cache)
    crashes = crash_index(cache / "osv" / "OSS-Fuzz.zip")
    frames = []
    for url in cfg["projects"]:
        d = pickle.loads((dataset_dir(cache, "fdata") / (repo_slug(url) + ".pkl")).read_bytes())
        if len(d):
            ev = crash_events(url, fix_table, crashes, cache)
            d["label"] = crash_labels(d, ev, horizon)
            d = pd.concat([d, crash_history_features(d, ev)], axis=1)
            frames.append(d)
    data = pd.concat(add_propagated(frames, cache), ignore_index=True)
    features = list(FUNCTION_FEATURES) + PROPAGATED_COLUMNS + CRASH_HISTORY_COLUMNS
    last = data["cutoff"].max()
    train = data[data["cutoff"] + pd.Timedelta(days=horizon) <= last]
    model = fit_crash_model(train, features)
    now = data[data["cutoff"] == last].copy()
    now["p_crash"] = model(now)
    top = (now.sort_values("p_crash", ascending=False).groupby("project").head(PER_PROJECT)
              [["project", "path", "name", "loc", "fuzz_reachable", "fuzz_dist", "p_crash"]])
    out = Path("results/fuzz")
    out.mkdir(parents=True, exist_ok=True)
    top.to_csv(out / "crash_targets.csv", index=False)
    summ = top.groupby("project").agg(targets=("name", "size"), reachable=("fuzz_reachable", "mean"))
    lines = [f"# Fuzz targets: likeliest next crash sites (forecast date {last.date()})", "",
             f"Crash-site model trained on quarters closed by that date; top {PER_PROJECT} functions per project. "
             f"{top['fuzz_reachable'].mean():.0%} of targets are reachable from an existing harness "
             "(focus fuzzing there); the rest need new harnesses.", "",
             summ.to_markdown(floatfmt=".2f"), "", top.to_markdown(index=False, floatfmt=".4f"), ""]
    (out / "crash_targets.md").write_text("\n".join(lines))
    print("\n".join(lines[:8]))


if __name__ == "__main__":
    main()
