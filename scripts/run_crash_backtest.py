"""Which functions will crash next? Backtest with crash-site labels.

Label: a function is positive at cutoff t if its name is in the sanitizer crash
state (top frames) of an OSS-Fuzz vulnerability whose fix commit lands in
[t, t + horizon). Frame names that match more than MAX_MATCHES functions in the
project (generic names such as `apply`) are skipped. Features are unchanged.

Compares, on crash labels: the model trained on patch sites (the existing
function model), a model trained on crash sites, and the baselines.
"""
from __future__ import annotations

import argparse
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from harbinger.code.graph import short_name  # noqa: E402
from harbinger.code.propagate import PROPAGATED_COLUMNS  # noqa: E402
from harbinger.data.osv import normalize_repo  # noqa: E402
from harbinger.forecast.crash_history import CRASH_HISTORY_COLUMNS, crash_history_features  # noqa: E402
from harbinger.forecast.function_features import FUNCTION_FEATURES  # noqa: E402
from harbinger.forecast.metrics import bootstrap_recall_diff, recall_at_effort, recall_at_top  # noqa: E402
from harbinger.labels.root_cause import crash_index, frame_function  # noqa: E402
from harbinger.pipeline import dataset_dir, evaluated, load_config, load_fix_table, load_project, repo_slug  # noqa: E402
from scripts.run_function_backtest import BASELINES, _lgbm, add_propagated, walk_forward  # noqa: E402

MAX_MATCHES = 5
TOP_FRAMES = 3


def crash_events(url, fix_table, crashes, cache) -> pd.DataFrame:
    """(fix_ts, frame, vuln_id, known_ts) for every OSS-Fuzz vulnerability of the project with a crash
    state; known_ts is when the fix was both committed and published in OSV."""
    p = load_project(url, fix_table, cache)
    ts = p.fixes.groupby("sha")["fix_ts"].min()
    fx = fix_table[(fix_table["repo"] == normalize_repo(url)) & fix_table["vuln_id"].isin(crashes)]
    rows = []
    for r in fx.itertuples():
        if r.commit not in ts.index:
            continue
        # no publication date: never treated as known (crash-history features skip it)
        known = pd.Timestamp.max.tz_localize("UTC") if pd.isna(r.published) else max(ts[r.commit], r.published)
        for f in crashes[r.vuln_id].frames[:TOP_FRAMES]:
            rows.append((ts[r.commit], frame_function(f), r.vuln_id, known))
    return pd.DataFrame(rows, columns=["fix_ts", "frame", "vuln_id", "known_ts"])


def crash_labels(d: pd.DataFrame, events: pd.DataFrame, horizon: int) -> np.ndarray:
    out = np.zeros(len(d), dtype=int)
    if events.empty:
        return out
    short = d["name"].map(short_name).to_numpy()
    for t, idx in d.groupby("cutoff").indices.items():
        end = t + pd.Timedelta(days=horizon)
        names = set(events.loc[(events["fix_ts"] >= t) & (events["fix_ts"] < end), "frame"])
        if not names:
            continue
        s = pd.Series(short[idx])
        counts = s.value_counts()
        ok = {n for n in names if 0 < counts.get(n, 0) <= MAX_MATCHES}
        out[idx] = s.isin(ok).to_numpy().astype(int)
    return out


def fit_crash_model(train: pd.DataFrame, features: list[str], n_seeds: int = 5, neg_frac: float = 0.1):
    """The backtest's crash-site model for forecasting forward: mean of n_seeds classifiers, each on
    all positives plus its own neg_frac sample of negatives (weighted back up), as walk_forward does.
    Returns a function rows -> probability."""
    lab = train["label"].to_numpy()
    models = []
    for k in range(n_seeds):
        rng = np.random.default_rng(0 if k == 0 else 1000 + k)
        tr = train[(lab == 1) | (rng.random(len(train)) < neg_frac)]
        models.append(_lgbm(k).fit(tr[features], tr["label"],
                                   sample_weight=np.where(tr["label"] == 1, 1.0, 1.0 / neg_frac)))
    return lambda rows: np.mean([m.predict_proba(rows[features])[:, 1] for m in models], axis=0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/projects.yaml")
    ap.add_argument("--cache", default=".cache")
    ap.add_argument("--out", default="results/functions")
    ap.add_argument("--explain-top", type=int, default=0,
                    help="save TreeSHAP reasons for each project's top-N crash forecasts and all positives")
    ap.add_argument("--save-preds", default=None,
                    help="pickle walk-forward scores (project, cutoff, path, name, p_crash_model, ...) here")
    ap.add_argument("--forecast-from", default=None,
                    help="only forecast quarters from this date (training still uses every earlier quarter); "
                         "with --append-to, add them to an existing predictions file and skip the metrics")
    ap.add_argument("--append-to", default=None, help="predictions pickle whose rows before --forecast-from are kept")
    ap.add_argument("--ranker", action="store_true",
                    help="also fit a LambdaRank crash model per (project, quarter): column p_crash_rank, "
                         "a ranking score for top-k targeting (not a probability)")
    ap.add_argument("--seeds", type=int, default=5,
                    help="crash model = mean of this many classifiers on independent negative samples "
                         "(1 = the single model used before Dec 2026)")
    ap.add_argument("--no-crash-history", action="store_true",
                    help="leave out the crash-history features (past crash frames by name) for the crash model, "
                         "as before Dec 2026; the patch model never uses them")
    args = ap.parse_args()
    cfg = load_config(args.config)
    cache = Path(args.cache)
    horizon = cfg["horizon_days"]
    fix_table, _ = load_fix_table(cfg, cache)
    crashes = crash_index(cache / "osv" / "OSS-Fuzz.zip")
    frames = []
    for url in cfg["projects"]:
        slot = dataset_dir(cache, "fdata") / (repo_slug(url) + ".pkl")
        d = pickle.loads(slot.read_bytes())
        if not len(d):
            continue
        d["patch_label"] = d["label"]
        ev = crash_events(url, fix_table, crashes, cache)
        d["crash_label"] = crash_labels(d, ev, horizon)
        if not args.no_crash_history:
            d = pd.concat([d, crash_history_features(d, ev)], axis=1)
        frames.append(d)
    frames = add_propagated(frames, cache)
    data = pd.concat(frames, ignore_index=True)
    features = list(FUNCTION_FEATURES) + PROPAGATED_COLUMNS
    print(f"{len(data):,} rows; crash positives {int(data['crash_label'].sum())}, "
          f"patch positives {int(data['patch_label'].sum())}, both {int((data.crash_label & data.patch_label).sum())}",
          flush=True)
    crash_features = features + ([] if args.no_crash_history else CRASH_HISTORY_COLUMNS)
    feats_keep = crash_features + ["path", "name", "project", "cutoff"]
    test_from = pd.Timestamp(args.forecast_from, tz="UTC") if args.forecast_from else None
    patch = walk_forward(data[feats_keep].assign(label=data["patch_label"]), horizon, features=features,
                         test_from=test_from)
    crash = walk_forward(data[feats_keep].assign(label=data["crash_label"], explain_also=data["patch_label"]),
                         horizon, features=crash_features,
                         explain_top=args.explain_top, test_from=test_from, ranker=args.ranker,
                         n_seeds=args.seeds)
    p = crash.rename(columns={"p_model": "p_crash_model", "p_rank": "p_crash_rank"})
    assert (p["path"].to_numpy() == patch["path"].to_numpy()).all()
    p["p_patch_model"] = patch["p_model"].to_numpy()
    p["p_line_crash"] = p["p_crash_model"] / np.maximum(p["loc"], 1)
    p["p_line_patch"] = p["p_patch_model"] / np.maximum(p["loc"], 1)
    if args.save_preds:
        keep = ["project", "cutoff", "path", "name", "loc", "label", "p_crash_model", "p_patch_model", "p_histsize",
                "p_fnhist", "p_size"]
        keep += ["p_crash_rank"] if args.ranker else []
        out = p[keep].copy()
        out["patch_label"] = patch["label"].to_numpy()
        if "why" in p:
            out["why"] = p["why"].to_numpy()
        if args.append_to:
            base = pd.read_pickle(args.append_to)
            out = pd.concat([base[base["cutoff"] < test_from], out], ignore_index=True)
        out.to_pickle(args.save_preds)
        if args.append_to:
            print(f"{args.save_preds}: {len(out):,} rows, cutoffs up to {out['cutoff'].max().date()}")
            return
    p = evaluated(p, cfg)  # metrics only on quarters whose label window has closed
    names = {"p_crash_model": "Model trained on crash sites", "p_patch_model": "Model trained on patch sites",
             "p_fnhist": "Baseline: function fix history", "p_size": "Baseline: function size (LOC)",
             "p_histsize": "Baseline: fix history, then size",
             "p_line_crash": "Crash model per line", "p_line_patch": "Patch model per line"}
    if args.ranker:
        names["p_crash_rank"] = "Crash ranker (LambdaRank per project-quarter)"
    table = pd.DataFrame({names[c]: {"top 1%": recall_at_top(p, c, 0.01), "top 5%": recall_at_top(p, c, 0.05),
                                     "20% of lines": recall_at_effort(p, c, 0.20)}
                          for c in names}).T
    ci = []
    pairs = [("p_crash_model", "p_patch_model", 0.01, None), ("p_crash_model", "p_patch_model", 0.05, None),
             ("p_crash_model", "p_histsize", 0.05, None), ("p_line_crash", "p_line_patch", 0.20, "loc")]
    if args.ranker:
        pairs += [("p_crash_rank", "p_crash_model", 0.01, None), ("p_crash_rank", "p_crash_model", 0.05, None)]
    for a, b, f, eff in pairs:
        r = bootstrap_recall_diff(p, a, b, f, effort_col=eff)
        ci.append({"model": names[a], "vs": names[b], "budget": f"{f:.0%}{' of lines' if eff else ''}",
                   "diff": r["diff"], "95% CI": f"[{r['ci_low']:+.3f}, {r['ci_high']:+.3f}]"})
    lines = ["# Which functions will crash next? (crash-site labels)", "",
             f"Positives: functions named in the top {TOP_FRAMES} crash frames of an OSS-Fuzz vulnerability fixed in the "
             f"next {horizon} days ({int(p['label'].sum())} positives in {len(p):,} scored function-forecasts). "
             "All models are scored on crash labels.", "",
             table.to_markdown(floatfmt=".3f"), "", pd.DataFrame(ci).to_markdown(index=False, floatfmt="+.3f"), ""]
    Path(args.out, "crash_summary.md").write_text("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
