"""Crash-site walk-forward backtest at a scale that does not fit in memory (300+ projects,
30M+ function-forecasts on a 15 GB machine).

Same model, features (incl. call-graph neighbours), labels and protocol as run_crash_backtest.py,
streamed:
  pass 1  each project once: crash labels (from the dataset if the scale build added them, else
          from the local clone), neighbour features, then (a) its rows written to disk split by
          quarter and (b) a training sample kept in memory: every positive plus 10% of negatives
          (weighted x10), exactly walk_forward's sampling, drawn per project with a fixed seed;
  pass 2  each quarter: train on the sample's quarters whose 90-day outcome is known by then,
          score that quarter's rows for every project, keep only scores.

  python scripts/scale_crash_backtest.py --config configs/projects_ossfuzz_all.yaml
"""
from __future__ import annotations

import argparse
import pickle
import shutil
import sys
import time
import zlib
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from harbinger.code.propagate import PROPAGATED_COLUMNS  # noqa: E402
from harbinger.forecast.function_features import FUNCTION_FEATURES  # noqa: E402
from harbinger.forecast.metrics import bootstrap_recall_diff, recall_at_effort, recall_at_top  # noqa: E402
from harbinger.labels.root_cause import crash_index  # noqa: E402
from harbinger.pipeline import dataset_dir, load_config, load_fix_table, repo_slug  # noqa: E402
from scripts.run_crash_backtest import crash_events, crash_labels  # noqa: E402
from scripts.run_function_backtest import BASELINES, _lgbm, _logit, add_propagated  # noqa: E402

FEATURES = list(FUNCTION_FEATURES) + PROPAGATED_COLUMNS
NEG_FRAC = 0.1


def prepare(cfg, cache: Path, work: Path) -> tuple[pd.DataFrame, list[str], dict]:
    """Pass 1. Returns the training sample, the projects used, and label sources."""
    horizon = cfg["horizon_days"]
    fix_table = crashes = None
    sample, used, source = [], [], {"dataset": 0, "clone": 0, "none": 0}
    for i, url in enumerate(cfg["projects"]):
        slot = dataset_dir(cache, "fdata") / (repo_slug(url) + ".pkl")
        if not slot.exists():
            continue
        d = pickle.loads(slot.read_bytes())
        if not len(d):
            continue
        if "crash_label" in d:
            source["dataset"] += 1
        elif (cache / "repos" / f"{repo_slug(url)}.git").exists():
            if fix_table is None:
                fix_table, _ = load_fix_table(cfg, cache)
                crashes = crash_index(cache / "osv" / "OSS-Fuzz.zip")
            d["crash_label"] = crash_labels(d, crash_events(url, fix_table, crashes, cache), horizon)
            source["clone"] += 1
        else:
            source["none"] += 1  # built elsewhere without crash labels and no clone here: skip
            continue
        if not (dataset_dir(cache, "fgraph") / f"{repo_slug(url)}.pkl").exists():
            continue
        d = add_propagated([d], cache)[0]
        d = d[FEATURES + ["project", "cutoff", "crash_label"]].rename(columns={"crash_label": "label"})
        num = [c for c in FEATURES if d[c].dtype != "float32"]
        d[num] = d[num].astype("float32")
        slug = repo_slug(url)
        for t, g in d.groupby("cutoff"):
            q = work / f"{pd.Timestamp(t):%Y%m%d}"
            q.mkdir(parents=True, exist_ok=True)
            (q / f"{slug}.pkl").write_bytes(pickle.dumps(g.reset_index(drop=True), protocol=5))
        rng = np.random.default_rng(zlib.crc32(slug.encode()))
        keep = (d["label"].to_numpy() == 1) | (rng.random(len(d)) < NEG_FRAC)
        sample.append(d[keep])
        used.append(url)
        if i % 20 == 0:
            print(f"  prepared {len(used)} projects", flush=True)
    return pd.concat(sample, ignore_index=True), used, source


def score(sample: pd.DataFrame, work: Path, horizon: int, score_from, seed: int = 0) -> pd.DataFrame:
    """Pass 2: one model per quarter, scores only."""
    cutoffs = sorted(sample["cutoff"].unique())
    outs = []
    for t in cutoffs:
        tr_cut = [c for c in cutoffs if c + pd.Timedelta(days=horizon) <= t]
        if len(tr_cut) < 4 or (score_from is not None and t < score_from):
            continue
        tr = sample[sample["cutoff"].isin(tr_cut)]
        if tr["label"].sum() < 30:
            continue
        w = np.where(tr["label"] == 1, 1.0, 1.0 / NEG_FRAC)
        clf = _lgbm(seed).fit(tr[FEATURES], tr["label"], sample_weight=w)
        cols = BASELINES["p_fnhist"]
        from sklearn.linear_model import LogisticRegression  # noqa: PLC0415
        lr = LogisticRegression(max_iter=1000).fit(np.log1p(tr[cols].clip(lower=0).to_numpy(float)), tr["label"])
        n = pos = 0
        for f in sorted((work / f"{pd.Timestamp(t):%Y%m%d}").glob("*.pkl")):
            g = pickle.loads(f.read_bytes())
            p = g[["project", "cutoff", "loc", "label"]].copy()
            p["p_model"] = clf.predict_proba(g[FEATURES])[:, 1].astype("float32")
            p_fnhist = lr.predict_proba(np.log1p(g[cols].clip(lower=0).to_numpy(float)))[:, 1]
            p["p_histsize"] = (p_fnhist + 1e-9 * np.log1p(g["loc"].to_numpy(float))).astype("float64")
            outs.append(p)
            n, pos = n + len(p), pos + int(p["label"].sum())
        print(f"  {pd.Timestamp(t).date()} train={len(tr):,} test={n:,} pos={pos}", flush=True)
    return pd.concat(outs, ignore_index=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/projects_ossfuzz_all.yaml")
    ap.add_argument("--cache", type=Path, default=Path(".cache"))
    ap.add_argument("--work", type=Path, default=Path("/tmp/harbinger_scale"))
    ap.add_argument("--score-from", default=None)
    ap.add_argument("--out", type=Path, default=Path("results/functions/crash_scale.md"))
    a = ap.parse_args()
    cfg = load_config(a.config)
    shutil.rmtree(a.work, ignore_errors=True)
    t0 = time.time()
    sample, used, source = prepare(cfg, a.cache, a.work)
    print(f"pass 1: {len(used)} projects, sample {len(sample):,} rows, {int(sample.label.sum())} positives, "
          f"labels from {source}, {time.time() - t0:.0f}s", flush=True)
    start = pd.Timestamp(a.score_from, tz="UTC") if a.score_from else None
    p = score(sample, a.work, cfg["horizon_days"], start)
    pd.to_pickle(p, a.cache / f"crash_scale_{Path(a.config).stem}.pkl")
    names = {"p_model": "Harbinger crash model", "p_histsize": "Baseline: fix history, then size"}
    table = pd.DataFrame({names[c]: {"top 1%": recall_at_top(p, c, 0.01), "top 5%": recall_at_top(p, c, 0.05),
                                     "20% of lines": recall_at_effort(p, c, 0.20)} for c in names}).T
    rows = []
    for f in (0.01, 0.05):
        r = bootstrap_recall_diff(p, "p_model", "p_histsize", f)
        rows.append({"budget": f"top {f:.0%}", "model minus baseline": f"{r['diff']:+.3f}",
                     "95% CI": f"[{r['ci_low']:+.3f}, {r['ci_high']:+.3f}]"})
    per = (p.groupby("project").agg(forecasts=("label", "size"), crash_sites=("label", "sum")))
    lines = ["# Crash-site forecasting at OSS-Fuzz scale", "",
             f"Projects: {p['project'].nunique()} (of {len(cfg['projects'])} listed; others had no C/C++ majority, "
             f"failed to clone, or no crash labels); scored quarters {p['cutoff'].min().date()} to "
             f"{p['cutoff'].max().date()} ({p['cutoff'].nunique()}); {len(p):,} function-forecasts; "
             f"{int(p['label'].sum())} crash-site positives in {int((per.crash_sites > 0).sum())} projects. "
             "Same features, model and protocol as results/functions/crash_summary.md, streamed so it fits in memory.",
             "", table.to_markdown(floatfmt=".3f"), "", pd.DataFrame(rows).to_markdown(index=False), ""]
    a.out.write_text("\n".join(lines))
    print("\n".join(lines))
    shutil.rmtree(a.work, ignore_errors=True)


if __name__ == "__main__":
    main()
