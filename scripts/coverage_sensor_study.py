"""Does OSS-Fuzz's own coverage, read as a sensor, improve crash-site forecasts?

Same walk-forward setup and crash-site labels as run_crash_backtest.py, trained twice with the
same seed: once on the usual features, once adding point-in-time Fuzz Introspector coverage
(lines hit at the cutoff, 90 days earlier, the change, newly hit, fuzzers reaching it,
undiscovered complexity). Reports are public only from about 2023, so both models are scored on
cutoffs from --score-from on; earlier quarters still train (coverage missing there).

  python scripts/fetch_introspector.py --config configs/projects.yaml
  python scripts/coverage_sensor_study.py --config configs/projects.yaml
"""
from __future__ import annotations

import argparse
import json
import pickle
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from harbinger.code.propagate import PROPAGATED_COLUMNS  # noqa: E402
from harbinger.data.introspector import COVERAGE_COLUMNS, attach_coverage  # noqa: E402
from harbinger.forecast.function_features import FUNCTION_FEATURES  # noqa: E402
from harbinger.forecast.metrics import bootstrap_recall_diff, recall_at_effort, recall_at_top  # noqa: E402
from harbinger.labels.root_cause import crash_index  # noqa: E402
from harbinger.pipeline import load_config, load_fix_table, repo_slug, dataset_dir  # noqa: E402
from scripts.run_crash_backtest import crash_events, crash_labels  # noqa: E402
from scripts.run_function_backtest import add_propagated, walk_forward  # noqa: E402


def frontier_table(d: pd.DataFrame) -> list[str]:
    """The fuzzer-frontier hypothesis, tested directly: how often does a function become a crash
    site in the next 90 days, split by what OSS-Fuzz's coverage said about it at the cutoff?"""
    k = d[d["cov_known"] == 1]
    state = pd.Series("covered before and now", index=k.index)
    state[k["cov_runtime_now"] == 0] = "not reached by any fuzzer"
    state[k["cov_newly_hit"] == 1] = "newly reached (last 90 days)"
    state[(k["cov_runtime_now"] == 1) & (k["cov_hit_delta"] > 0) & (k["cov_newly_hit"] == 0)] = \
        "covered, coverage grew"
    g = k.groupby(state)["label"].agg(functions="size", crash_sites="sum")
    g["rate per 1,000"] = 1000 * g["crash_sites"] / g["functions"]
    base = 1000 * k["label"].mean()
    g["vs average"] = g["rate per 1,000"] / base
    return ["## The fuzzer frontier", "",
            "Crash-site rate in the next 90 days by coverage state at the cutoff "
            f"(functions with a matched report; average {base:.2f} per 1,000).", "",
            g.sort_values("rate per 1,000", ascending=False).to_markdown(floatfmt=".2f"), ""]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/projects.yaml")
    ap.add_argument("--cache", type=Path, default=Path(".cache"))
    ap.add_argument("--score-from", default="2023-04-01")
    ap.add_argument("--out", type=Path, default=Path("results/functions/coverage_sensor.md"))
    a = ap.parse_args()
    cfg = load_config(a.config)
    horizon = cfg["horizon_days"]
    fix_table, _ = load_fix_table(cfg, a.cache)
    crashes = crash_index(a.cache / "osv" / "OSS-Fuzz.zip")
    names = json.loads((a.cache / "introspector" / "names.json").read_text())
    frames = []
    WANTED = set(FUNCTION_FEATURES) | set(COVERAGE_COLUMNS) | {"path", "name", "project", "cutoff", "crash_label"}
    for url in cfg["projects"]:
        slot = dataset_dir(a.cache, "fdata") / (repo_slug(url) + ".pkl")
        if not slot.exists():
            continue
        d = pickle.loads(slot.read_bytes())
        if not len(d):
            continue
        d["crash_label"] = crash_labels(d, crash_events(url, fix_table, crashes, a.cache), horizon)
        d = attach_coverage(d, url, names, a.cache)
        frames.append(d.drop(columns=[c for c in d.columns if c not in WANTED], errors="ignore"))
    frames = add_propagated(frames, a.cache)
    data = pd.concat(frames, ignore_index=True)
    base = list(FUNCTION_FEATURES) + PROPAGATED_COLUMNS
    keep = base + COVERAGE_COLUMNS + ["path", "name", "project", "cutoff"]
    d = data[keep].assign(label=data["crash_label"])
    del data, frames  # 63 projects are ~6.6M rows: keep one copy, in float32
    num = [c for c in d.select_dtypes(["float64", "int64"]).columns if c != "label"]
    d[num] = d[num].astype("float32")
    print(f"{len(d):,} rows; coverage known for {float(d.cov_known.mean()):.1%} of rows", flush=True)
    start = pd.Timestamp(a.score_from, tz="UTC")
    p0 = walk_forward(d, horizon, features=base, test_from=start)
    p1 = walk_forward(d, horizon, features=base + COVERAGE_COLUMNS, test_from=start)
    assert (p0["path"].to_numpy() == p1["path"].to_numpy()).all()
    p = p0.rename(columns={"p_model": "p_base"})
    p["p_cov"] = p1["p_model"].to_numpy()
    p = p[p["cutoff"] >= pd.Timestamp(a.score_from, tz="UTC")]
    cov = d.loc[:, COVERAGE_COLUMNS + ["label", "cutoff"]]
    pd.to_pickle({"preds": p, "coverage": cov}, a.cache / f"coverage_sensor_{Path(a.config).stem}.pkl")
    matched = float(d.loc[d["cutoff"] >= pd.Timestamp(a.score_from, tz="UTC"), "cov_known"].mean())
    names_ = {"p_base": "Crash model, usual features", "p_cov": "Crash model + OSS-Fuzz coverage sensor",
              "p_histsize": "Baseline: fix history, then size"}
    table = pd.DataFrame({names_[c]: {"top 1%": recall_at_top(p, c, 0.01), "top 5%": recall_at_top(p, c, 0.05),
                                      "20% of lines": recall_at_effort(p, c, 0.20)} for c in names_}).T
    rows = []
    for f in (0.01, 0.05):
        r = bootstrap_recall_diff(p, "p_cov", "p_base", f)
        rows.append({"budget": f"top {f:.0%}", "coverage minus usual": f"{r['diff']:+.3f}",
                     "95% CI": f"[{r['ci_low']:+.3f}, {r['ci_high']:+.3f}]"})
    lines = ["# Coverage sensor: does OSS-Fuzz's own coverage improve crash-site forecasts?", "",
             f"Projects: {p['project'].nunique()}; scored cutoffs {p['cutoff'].min().date()} to {p['cutoff'].max().date()} "
             f"({p['cutoff'].nunique()} quarters), {len(p):,} function-forecasts, {int(p['label'].sum())} crash-site positives. "
             f"Coverage report matched for {matched:.1%} of scored functions.",
             "", table.to_markdown(floatfmt=".3f"), "", pd.DataFrame(rows).to_markdown(index=False), ""]
    lines += frontier_table(d[d["cutoff"] >= pd.Timestamp(a.score_from, tz="UTC")])
    a.out.write_text("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
