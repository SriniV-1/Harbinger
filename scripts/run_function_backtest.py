"""Function-level walk-forward backtest: which functions get the next security fix?

Usage: python scripts/run_function_backtest.py [--projects N] [--rebuild] [--out results/functions]

Per project and quarterly cutoff T: function inventory at the last commit before T
(plus fuzz harnesses in-repo and in google/oss-fuzz), call-graph features, file-level
features, and function fix history known before T. Label: the function is changed by
a security fix committed in [T, T + 90 days). Datasets are cached per project.
"""
from __future__ import annotations

import argparse
import pickle
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier, LGBMRanker
from sklearn.linear_model import LogisticRegression

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from harbinger.code.fix_map import map_fixes  # noqa: E402
from harbinger.code.graph import GRAPH_FEATURES, build_edges, graph_features  # noqa: E402
from harbinger.code.propagate import PROPAGATED_COLUMNS, propagated_features  # noqa: E402
from harbinger.code.inventory import BlobCache, commit_before, function_inventory  # noqa: E402
from harbinger.code.sidecar import SidecarHarnesses  # noqa: E402
from harbinger.code.ossfuzz import OSS_FUZZ_URL, external_harnesses, project_index  # noqa: E402
from harbinger.data.git_history import clone_or_update, files_at  # noqa: E402
from harbinger.forecast.hybrid import hybrid_score  # noqa: E402
from harbinger.forecast.candidates import filter_candidates  # noqa: E402
from harbinger.forecast.features import build_features  # noqa: E402
from harbinger.forecast.function_features import (  # noqa: E402
    FUNCTION_FEATURES, build_function_features, function_fix_table,
)
from harbinger.forecast.metrics import bootstrap_recall_diff, recall_at_effort, score  # noqa: E402
from harbinger.pipeline import (dataset_dir, evaluated, forecast_only_cutoffs, load_config, load_fix_table,  # noqa: E402
                                load_project, quarterly_cutoffs, repo_slug)

BASELINES = {
    "p_fnhist": ["fn_sec_fixes_all", "name_sec_fixes_all"],
    "p_filehist": ["f_sec_fixes_all"],
    "p_churn": ["f_n_commits_365"],
    "p_size": ["loc"],
    "p_complexity": ["cyclomatic"],
}
NAMES = {
    "p_model": "Harbinger function model", "p_fnhist": "Baseline: function fix history",
    "p_filehist": "Baseline: file fix history", "p_churn": "Baseline: file churn",
    "p_size": "Baseline: function size (LOC)", "p_complexity": "Baseline: cyclomatic complexity",
    "p_histsize": "Baseline: fix history, then size",
    "p_hybrid": "Hybrid: fixed before first, then model",
    "p_hybrid_line": "Hybrid per line: fixed before first, then model per line",
}


def dataset_edges(inv: pd.DataFrame, edges: np.ndarray, rows: pd.DataFrame) -> np.ndarray:
    """Call edges re-indexed onto dataset rows (harness and merged duplicates collapse)."""
    pos = {k: i for i, k in enumerate(zip(rows["path"], rows["name"]))}
    key = [pos.get(k, -1) for k in zip(inv["path"], inv["name"])]
    key = np.asarray(key, dtype=np.int64)
    if len(edges) == 0:
        return np.zeros((0, 2), dtype=np.int32)
    e = key[edges]
    e = e[(e[:, 0] >= 0) & (e[:, 1] >= 0) & (e[:, 0] != e[:, 1])]
    return np.unique(e, axis=0).astype(np.int32)


def project_dataset(url, fix_table, cache: Path, cutoffs, horizon, oss_repo, oss_cache, oss_index,
                    graphs: dict | None = None, sidecars: SidecarHarnesses | None = None) -> pd.DataFrame:
    p = load_project(url, fix_table, cache)
    blob_cache = BlobCache(cache / "functions" / f"{p.repo_dir.name}.pkl")
    fmap = map_fixes(p.repo_dir, p.fixes["sha"].unique().tolist(), blob_cache)
    fn_fixes = function_fix_table(fmap, p.fixes)
    frames = []
    for t in cutoffs:
        commit = commit_before(p.repo_dir, t)
        if not commit:
            continue
        files_t = filter_candidates(files_at(p.repo_dir, t), p.fixes, t)
        ff = build_features(p.log, p.fixes, files_t, t, horizon)
        if ff.empty:
            continue
        inv = function_inventory(p.repo_dir, commit, blob_cache, include_harnesses=True)
        oss_commit = commit_before(oss_repo, t)
        if oss_commit not in oss_index:
            oss_index[oss_commit] = project_index(oss_repo, oss_commit)
        ext = external_harnesses(oss_repo, url, t, oss_cache, oss_index[oss_commit])
        side = sidecars.rows(url, t) if sidecars is not None else pd.DataFrame()
        inv = pd.concat([x for x in (inv, ext, side) if len(x)], ignore_index=True)
        if inv.empty:
            continue
        edges = build_edges(inv)
        g = graph_features(inv, edges)
        rows = build_function_features(inv, g, ff, fn_fixes, t, horizon)
        if rows.empty:
            continue
        if graphs is not None:
            graphs[t] = dataset_edges(inv, edges, rows)
        num = rows[FUNCTION_FEATURES].astype(np.float32)
        frames.append(pd.concat([rows[["path", "name", "label"]], num], axis=1).assign(project=p.name, cutoff=t))
    oss_cache.save()
    if sidecars is not None:
        sidecars.save()
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def _logit(train, test, cols):
    m = LogisticRegression(max_iter=1000).fit(np.log1p(train[cols].clip(lower=0).to_numpy(float)), train["label"])
    return m.predict_proba(np.log1p(test[cols].clip(lower=0).to_numpy(float)))[:, 1]


LGBM_PARAMS: dict = {}


def _lgbm(seed):
    params = dict(n_estimators=400, learning_rate=0.03, num_leaves=31, min_child_samples=100)
    params.update(LGBM_PARAMS)
    return LGBMClassifier(**params,
                          subsample=0.8, subsample_freq=1, colsample_bytree=0.7, reg_lambda=1.0,
                          random_state=seed, verbose=-1)


def _lgbm_ranker(seed):
    """LambdaRank twin of _lgbm: same trees, ranking loss within each (project, cutoff) group."""
    return LGBMRanker(n_estimators=400, learning_rate=0.03, num_leaves=31, min_child_samples=100,
                      subsample=0.8, subsample_freq=1, colsample_bytree=0.7, reg_lambda=1.0,
                      lambdarank_truncation_level=200, label_gain=[0, 1], random_state=seed, verbose=-1)


def add_propagated(frames: list[pd.DataFrame], cache: Path) -> list[pd.DataFrame]:
    """Attach neighbor features to each project's rows using its saved call graphs."""
    out = []
    for d in frames:
        if d.empty:
            continue
        slot = dataset_dir(cache, "fgraph") / (d["project"].iloc[0].replace("/", "__") + ".pkl")
        graphs = pickle.loads(slot.read_bytes())
        parts = []
        for t, rows in d.groupby("cutoff", sort=False):
            e = graphs.get(t, np.zeros((0, 2), dtype=np.int32))
            parts.append(propagated_features(rows.reset_index(drop=True), e).set_index(rows.index))
        out.append(pd.concat([d, pd.concat(parts)], axis=1))
    return out


def explain_rows(clf, test: pd.DataFrame, features: list[str], top: int, keep: int = 12) -> list:
    """TreeSHAP contributions for each project's top `top` rows by p_model and for every positive."""
    rank = test.groupby("project")["p_model"].rank(ascending=False, method="first")
    also = test["explain_also"] == 1 if "explain_also" in test else False  # e.g. patch sites, for the app
    sel = ((rank <= top) | (test["label"] == 1) | also).to_numpy()
    out: list = [None] * len(test)
    if not sel.any():
        return out
    x = test.loc[sel, features]
    contrib = clf.booster_.predict(x, pred_contrib=True)[:, :-1]
    vals = x.to_numpy(float)
    for i, row in zip(np.flatnonzero(sel), range(len(x))):
        order = np.argsort(-np.abs(contrib[row]))[:keep]
        out[i] = [(features[j], float(vals[row, j]), round(float(contrib[row, j]), 4)) for j in order]
    return out


def walk_forward(data: pd.DataFrame, horizon: int, neg_frac: float = 0.1, min_train=4, seed=0,
                 features: list[str] | None = None, loc_powers: tuple[float, ...] = (),
                 tier_model: bool = False, explain_top: int = 0, test_from=None, ranker: bool = False,
                 n_seeds: int = 1):
    """Walk-forward LightGBM. For each power a in `loc_powers`, also fit a model
    whose training rows are weighted by loc**-a (normalized to the same total
    weight), giving column p_model_lw{a}: an effort-aware model that cares more
    about getting small functions right, since a line budget buys more of them.

    With `tier_model`, also fit a small model on previously fixed functions only
    (column p_tier, NaN elsewhere): the top 1% of a ranking is almost all inside
    that tier, where the pooled model is dominated by the 98% with no history.

    With `explain_top` > 0, column `why` holds, for each project's top `explain_top` functions
    and every positive, the LightGBM feature contributions (log-odds, TreeSHAP) as a list of
    (feature, value, contribution) sorted by |contribution|; None elsewhere.

    With `ranker`, also fit a LambdaRank model on the same training rows, grouped by
    (project, cutoff): column p_rank, a within-forecast ranking score (not a probability,
    so not for per-line ranking or calibration).

    With `n_seeds` > 1, p_model is the mean of n_seeds classifiers, the first on the usual
    training sample and each other one on its own fresh negative sample (generator seed
    1000 + k) with tree seed seed + k. Explanations use the first model."""
    features = features or FUNCTION_FEATURES
    cutoffs = sorted(data["cutoff"].unique())
    rng = np.random.default_rng(seed)
    outs = []
    for t in cutoffs:
        tr_cut = [c for c in cutoffs if c + pd.Timedelta(days=horizon) <= t]
        if len(tr_cut) < min_train or (test_from is not None and t < test_from):
            continue  # (test_from: only forecast these quarters; training still uses all earlier ones)
        # Sample negatives before materialising rows (same draws as sampling a full copy, far less
        # memory: the full training window is millions of rows at 60+ projects).
        in_tr = data["cutoff"].isin(tr_cut).to_numpy()
        lab = data["label"].to_numpy()
        if lab[in_tr].sum() < 30:
            continue
        keep = np.zeros(len(data), dtype=bool)
        keep[in_tr] = (lab[in_tr] == 1) | (rng.random(int(in_tr.sum())) < neg_frac)
        tr = data[keep]
        w = np.where(tr["label"] == 1, 1.0, 1.0 / neg_frac)
        test = data[data["cutoff"] == t].copy()
        for name, cols in BASELINES.items():
            test[name] = _logit(tr, test, cols)
        # Explicit two-key heuristic: past fixes first, then bigger functions first.
        test["p_histsize"] = test["p_fnhist"] + 1e-9 * np.log1p(test["loc"].to_numpy(float))
        clf = _lgbm(seed).fit(tr[features], tr["label"], sample_weight=w)
        test["p_model"] = clf.predict_proba(test[features])[:, 1]
        for k in range(1, n_seeds):
            kr = np.random.default_rng(1000 + k)
            kk = np.zeros(len(data), dtype=bool)
            kk[in_tr] = (lab[in_tr] == 1) | (kr.random(int(in_tr.sum())) < neg_frac)
            ktr = data[kk]
            km = _lgbm(seed + k).fit(ktr[features], ktr["label"],
                                     sample_weight=np.where(ktr["label"] == 1, 1.0, 1.0 / neg_frac))
            test["p_model"] += km.predict_proba(test[features])[:, 1]
        test["p_model"] /= n_seeds
        if ranker:
            rtr = tr.sort_values(["project", "cutoff"], kind="stable")
            groups = rtr.groupby(["project", "cutoff"], sort=False).size().to_numpy()
            rk = _lgbm_ranker(seed).fit(rtr[features], rtr["label"], group=groups)
            test["p_rank"] = rk.predict(test[features])
        if explain_top:
            test["why"] = explain_rows(clf, test, features, explain_top)
        if tier_model:
            hist_tr = (tr["fn_sec_fixes_all"] > 0) | (tr["name_sec_fixes_all"] > 0)
            hist_te = (test["fn_sec_fixes_all"] > 0) | (test["name_sec_fixes_all"] > 0)
            test["p_tier"] = np.nan
            if tr.loc[hist_tr, "label"].sum() >= 10 and hist_te.any():
                tm = LGBMClassifier(n_estimators=200, learning_rate=0.03, num_leaves=7, min_child_samples=20,
                                    subsample=0.8, subsample_freq=1, colsample_bytree=0.7, reg_lambda=1.0,
                                    random_state=seed, verbose=-1)
                tm.fit(tr.loc[hist_tr, features], tr.loc[hist_tr, "label"], sample_weight=w[hist_tr.to_numpy()])
                test.loc[hist_te, "p_tier"] = tm.predict_proba(test.loc[hist_te, features])[:, 1]
        for a in loc_powers:
            lw = w * np.maximum(tr["loc"].to_numpy(float), 1) ** -a
            lw *= w.sum() / lw.sum()
            m = _lgbm(seed).fit(tr[features], tr["label"], sample_weight=lw)
            test[f"p_model_lw{a:g}"] = m.predict_proba(test[features])[:, 1]
        outs.append(test.drop(columns=[f for f in features if f != "loc"]))
        print(f"  {t.date()} train={len(tr):,} test={len(test):,} pos={int(test['label'].sum())}", flush=True)
    return pd.concat(outs, ignore_index=True)


EFFORT_FRACS = (0.01, 0.05, 0.20)


REACH = ["fuzz_reachable", "fuzz_dist", "fuzz_entries_reaching", "proj_has_harness"]


def ablate(features: list[str], groups: list[str]) -> list[str]:
    """Drop feature groups: 'reach' (fuzz reachability, incl. propagated copies)
    or 'graph' (every call-graph feature, incl. all neighbor propagation)."""
    out = list(features)
    for g in groups:
        if g == "reach":
            out = [f for f in out if f not in REACH and not f.endswith("_fuzz_reachable")]
        elif g == "graph":
            out = [f for f in out if f not in GRAPH_FEATURES and f not in PROPAGATED_COLUMNS]
        else:
            raise ValueError(f"unknown ablation group {g!r}")
    return out


def attach_loc(preds: pd.DataFrame, data: pd.DataFrame) -> pd.DataFrame:
    """Recover `loc` for predictions saved without it. walk_forward keeps each
    test cutoff's rows in dataset order, so the rows line up one to one."""
    src = pd.concat([data[data["cutoff"] == t] for t in preds["cutoff"].unique()], ignore_index=True)
    assert len(src) == len(preds)
    assert (src["path"].to_numpy() == preds["path"].to_numpy()).all()
    assert (src["name"].to_numpy() == preds["name"].to_numpy()).all()
    return preds.assign(loc=src["loc"].to_numpy())


def effort_tables(preds: pd.DataFrame, cols: list[str]):
    loc = np.maximum(preds["loc"].to_numpy(float), 1)
    p = preds.copy()
    p["p_model_density"] = p["p_model"] / loc
    lw_cols = [c for c in p.columns if c.startswith("p_model_lw")]
    for c in lw_cols:
        p[c + "_density"] = p[c] / loc
    p["p_fnhist_density"] = p["p_fnhist"] / loc
    names = {**NAMES, "p_model_density": "Harbinger per line", "p_fnhist_density": "Fix history per line"}
    for c in lw_cols:
        a = c.removeprefix("p_model_lw")
        names[c] = f"Harbinger trained with 1/LOC^{a} weights"
        names[c + "_density"] = f"Harbinger trained with 1/LOC^{a} weights, per line"
    all_cols = [*cols, "p_model_density", "p_fnhist_density", *lw_cols, *[c + "_density" for c in lw_cols]]
    table = pd.DataFrame(
        {names[c]: {f"recall @ {f:.0%} of lines": recall_at_effort(p, c, f) for f in EFFORT_FRACS} for c in all_cols}
    ).T
    rows = []
    hyb = ["p_hybrid_line"] if "p_hybrid_line" in p.columns else []
    for a in ("p_model", "p_model_density", *hyb, *[c + "_density" for c in lw_cols]):
        for b in ("p_fnhist", "p_fnhist_density", "p_histsize", "p_size"):
            for f in (0.05, 0.20):
                r = bootstrap_recall_diff(p, a, b, f, effort_col="loc")
                rows.append({"model": names[a], "vs": names[b], "lines read": f"{f:.0%}", "recall diff": r["diff"],
                             "95% CI": f"[{r['ci_low']:+.3f}, {r['ci_high']:+.3f}]", "P(model better)": r["p_a_better"]})
    return table, pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/projects.yaml")
    ap.add_argument("--cache", default=".cache")
    ap.add_argument("--out", default="results/functions")
    ap.add_argument("--projects", type=int, default=0, help="only the first N projects (0 = all)")
    ap.add_argument("--rebuild", action="store_true")
    ap.add_argument("--build-only", action="store_true")
    ap.add_argument("--report-only", action="store_true", help="reuse cached predictions")
    ap.add_argument("--propagate", action="store_true", help="add call-graph neighbor features")
    ap.add_argument("--min-child", type=int, default=100)
    ap.add_argument("--tag", default="")
    ap.add_argument("--drop", default="", help="ablation: comma list of feature groups (reach, graph)")
    ap.add_argument("--tier-model", action="store_true", help="also fit a model on previously fixed functions")
    ap.add_argument("--loc-powers", default="", help="comma list, e.g. 0.5,1: also train LOC-weighted models")
    args = ap.parse_args()
    cfg = load_config(args.config)
    cache, out = Path(args.cache), Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    horizon = cfg["horizon_days"]
    cutoffs = quarterly_cutoffs(cfg["cutoff_start"], cfg["cutoff_end"], cfg["cutoff_step_months"])
    cutoffs += forecast_only_cutoffs(cfg)
    fix_table, _ = load_fix_table(cfg, cache)
    oss_repo = clone_or_update(OSS_FUZZ_URL, cache / "repos")
    oss_cache = BlobCache(cache / "functions" / f"{oss_repo.name}.pkl")
    oss_index: dict = {}
    sidecars = SidecarHarnesses(cache)
    urls = cfg["projects"][: args.projects or None]
    frames = []
    for url in urls:
        slot = dataset_dir(cache, "fdata") / (repo_slug(url) + ".pkl")
        if slot.exists() and not args.rebuild:
            d = pickle.loads(slot.read_bytes())
            missing = [t for t in cutoffs if len(d) and t not in set(d["cutoff"])]
            if missing and missing[0] > pd.Timestamp(cfg["cutoff_end"], tz="UTC"):
                # a built project only lacks the newest (forecast-only) quarters: add just those
                gslot = dataset_dir(cache, "fgraph") / slot.name
                graphs = pickle.loads(gslot.read_bytes()) if gslot.exists() else {}
                new = project_dataset(url, fix_table, cache, missing, horizon, oss_repo, oss_cache, oss_index,
                                      graphs, sidecars)
                if len(new):
                    # columns added after a build (e.g. crash_label) are recomputed by the scripts that use them
                    d = pd.concat([d, new.reindex(columns=d.columns)], ignore_index=True)
                    slot.write_bytes(pickle.dumps(d, protocol=pickle.HIGHEST_PROTOCOL))
                    gslot.parent.mkdir(parents=True, exist_ok=True)
                    gslot.write_bytes(pickle.dumps(graphs, protocol=pickle.HIGHEST_PROTOCOL))
                print(f"{url}: +{len(new):,} rows for {', '.join(str(t.date()) for t in missing)}", flush=True)
            if not args.build_only:  # building only: no need to hold finished projects in memory
                frames.append(d)
            continue
        t0 = time.time()
        graphs: dict = {}
        try:
            if cfg.get("min_c_share"):  # large lists include Go/Rust/Python repos: skip those here
                from scripts.build_shard import c_share
                share, _ = c_share(clone_or_update(url, cache / "repos"))
                if share < cfg["min_c_share"]:
                    print(f"{url}: skipped, {share:.0%} C/C++", flush=True)
                    slot.parent.mkdir(parents=True, exist_ok=True)
                    slot.write_bytes(pickle.dumps(pd.DataFrame()))  # marks it done; empty frames are dropped
                    continue
            d = project_dataset(url, fix_table, cache, cutoffs, horizon, oss_repo, oss_cache, oss_index, graphs,
                                sidecars)
        except Exception as e:  # one broken repo must not stop a 300-project build
            print(f"{url}: error {type(e).__name__}: {str(e)[:200]}", flush=True)
            continue
        slot.parent.mkdir(parents=True, exist_ok=True)
        slot.write_bytes(pickle.dumps(d, protocol=pickle.HIGHEST_PROTOCOL))
        gslot = dataset_dir(cache, "fgraph") / slot.name
        gslot.parent.mkdir(parents=True, exist_ok=True)
        gslot.write_bytes(pickle.dumps(graphs, protocol=pickle.HIGHEST_PROTOCOL))
        print(f"{url}: {len(d):,} rows, {int(d['label'].sum()) if len(d) else 0} positives, "
              f"{time.time() - t0:.0f}s", flush=True)
        frames.append(d)
    if args.build_only:
        return
    LGBM_PARAMS["min_child_samples"] = args.min_child
    features = list(FUNCTION_FEATURES)
    tag = args.tag
    if args.propagate:
        frames = add_propagated([f for f in frames if len(f)], cache)
        features += PROPAGATED_COLUMNS
        tag += "_propagated"
    if args.drop:
        features = ablate(features, args.drop.split(","))
        tag += "_no_" + "_".join(args.drop.split(","))
    data = pd.concat([f for f in frames if len(f)], ignore_index=True)
    print(f"dataset: {len(data):,} function-forecasts, {int(data['label'].sum())} positives", flush=True)
    pred_path = dataset_dir(cache, "fdata") / f"predictions{tag}.pkl"
    if args.report_only and pred_path.exists():
        preds = pd.read_pickle(pred_path)
        if "loc" not in preds.columns:  # predictions saved before loc was kept
            preds = attach_loc(preds, data)
    else:
        preds = walk_forward(data, horizon, features=features,
                             loc_powers=tuple(float(x) for x in args.loc_powers.split(",") if x),
                             tier_model=args.tier_model)
        preds.to_pickle(pred_path)
    preds = evaluated(preds, cfg)  # forecast-only quarters (labels still open) are not scored
    preds["p_hybrid"] = hybrid_score(preds)
    preds["p_hybrid_line"] = hybrid_score(preds, per_line=True)
    cols = ["p_model", "p_hybrid", "p_hybrid_line", *BASELINES, "p_histsize"]
    overall = pd.DataFrame({NAMES[c]: score(preds, c) for c in cols}).T
    ci_rows = []
    for a, b in [*[("p_model", b) for b in [*BASELINES, "p_histsize"]],
                 ("p_hybrid", "p_histsize"), ("p_hybrid", "p_model")]:
        for frac in (0.01, 0.05):
            r = bootstrap_recall_diff(preds, a, b, frac)
            ci_rows.append({"model": NAMES[a], "vs": NAMES[b], "top": f"{frac:.0%}", "recall diff": r["diff"],
                            "95% CI": f"[{r['ci_low']:+.3f}, {r['ci_high']:+.3f}]",
                            "P(model better)": r["p_a_better"]})
    ci = pd.DataFrame(ci_rows)
    effort, effort_ci = effort_tables(preds, cols)
    clf = _lgbm(0).fit(data[features], data["label"])
    imp = pd.Series(clf.booster_.feature_importance("gain"), index=features)
    imp = (imp / imp.sum()).sort_values(ascending=False).head(15)
    lines = [
        "# Function-level backtest: which functions get the next security fix?", "",
        f"Projects: {preds['project'].nunique()} · evaluation cutoffs: {preds['cutoff'].nunique()} · "
        f"function-forecasts scored: {len(preds):,} · functions that got a security fix: {int(preds['label'].sum()):,}",
        "", "Recall is measured within each project's ranking for each forecast date.", "",
        overall.to_markdown(floatfmt=".4f"), "",
        "## Is the lead real? (cluster bootstrap over project-quarters, 2,000 resamples)", "",
        ci.to_markdown(index=False, floatfmt="+.3f"), "",
        "## Effort-aware: share of fixed functions found after reading X% of the code", "",
        "A reviewer reads functions in ranked order until a budget of lines is spent. "
        "Ranking big functions first is no longer free. 'per line' variants rank by "
        "forecast divided by function length.", "",
        effort.to_markdown(floatfmt=".3f"), "",
        effort_ci.to_markdown(index=False, floatfmt="+.3f"), "",
        "## Most important features (share of gain)", "",
        imp.rename("share").to_frame().to_markdown(floatfmt=".3f"), "",
    ]
    (out / f"summary{tag}.md").write_text("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
