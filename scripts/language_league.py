"""Language league table: how well Harbinger forecasts the next security-fix sites, per language.

For each language config (configs/lang_*.yaml, plus the C/C++ OSS-Fuzz benchmark), run the same
walk-forward model on that language's own projects and score it against the same simple rules:
fix history, then size. Rows are ranked by how much the model beats the best rule at the top 1%
of functions (the budget a reviewer can actually read), with a paired bootstrap interval.

  python scripts/language_league.py configs/projects.yaml configs/lang_python.yaml ...
"""
from __future__ import annotations

import argparse
import pickle
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from harbinger.code.parse import ENABLED  # noqa: E402
from harbinger.forecast.function_features import FUNCTION_FEATURES  # noqa: E402
from harbinger.forecast.metrics import bootstrap_recall_diff, recall_at_effort, recall_at_top  # noqa: E402
from harbinger.pipeline import dataset_dir, load_config, repo_slug  # noqa: E402
from scripts.run_function_backtest import walk_forward  # noqa: E402

LABEL = {"c-cpp": "C/C++"}


def language_label() -> str:
    langs = sorted(ENABLED - {"tsx"})
    key = "-".join(langs)
    return LABEL.get(key, " / ".join(x.capitalize().replace("script", "Script") for x in langs))


def run(config: Path, cache: Path, score_from: str | None) -> dict | None:
    cfg = load_config(config)
    frames = []
    for url in cfg["projects"]:
        slot = dataset_dir(cache, "fdata") / (repo_slug(url) + ".pkl")
        if slot.exists():
            d = pickle.loads(slot.read_bytes())
            if len(d):
                frames.append(d)
    if not frames:
        return None
    data = pd.concat(frames, ignore_index=True)
    cols = [c for c in data.select_dtypes(["float64", "int64"]).columns if c != "label"]
    data[cols] = data[cols].astype("float32")
    start = pd.Timestamp(score_from, tz="UTC") if score_from else None
    p = walk_forward(data, cfg["horizon_days"], features=list(FUNCTION_FEATURES), test_from=start)
    if p.empty or p["label"].sum() == 0:
        return None
    b1 = bootstrap_recall_diff(p, "p_model", "p_histsize", 0.01)
    b5 = bootstrap_recall_diff(p, "p_model", "p_histsize", 0.05)
    return {
        "language": language_label(), "projects": p["project"].nunique(), "quarters": p["cutoff"].nunique(),
        "function-forecasts": len(p), "fix sites": int(p["label"].sum()),
        "model top 1%": recall_at_top(p, "p_model", 0.01), "rule top 1%": recall_at_top(p, "p_histsize", 0.01),
        "gain top 1%": b1["diff"], "gain CI": f"[{b1['ci_low']:+.3f}, {b1['ci_high']:+.3f}]",
        "model top 5%": recall_at_top(p, "p_model", 0.05), "rule top 5%": recall_at_top(p, "p_histsize", 0.05),
        "gain top 5%": b5["diff"], "gain 5% CI": f"[{b5['ci_low']:+.3f}, {b5['ci_high']:+.3f}]",
        "model 20% of lines": recall_at_effort(p, "p_model", 0.20),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("configs", nargs="+", type=Path)
    ap.add_argument("--cache", type=Path, default=Path(".cache"))
    ap.add_argument("--score-from", default=None, help="only forecast quarters from this date on")
    ap.add_argument("--out", type=Path, default=Path("results/languages/league.md"))
    a = ap.parse_args()
    rows = []
    for c in a.configs:
        r = run(c, a.cache, a.score_from)
        print(c, r, flush=True)
        if r:
            rows.append(r)
    t = pd.DataFrame(rows).sort_values("gain top 1%", ascending=False)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text("\n".join([
        "# Language league: forecasting the next security-fix sites, by language", "",
        "Same model and walk-forward protocol for every language, trained and scored on that language's "
        "own projects. Recall = share of next-quarter fix sites inside the top-ranked functions. "
        "'Rule' = fix history, then size (the strongest simple rule). Gain CI is a paired bootstrap over "
        "(project, quarter). Labels are patch sites (functions changed by a security fix); for C/C++ the "
        "crash-site benchmark is in results/functions. Scored quarters: those from --score-from on.", "",
        t.to_markdown(index=False, floatfmt=".3f"), ""]))
    print(a.out.read_text())


if __name__ == "__main__":
    main()
