"""Next-move forecaster: train on simulated intrusions, test on new networks and unseen attackers.

Usage: python scripts/run_next_move.py [--train-nets 40] [--test-nets 20] [--episodes 10]
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from lightgbm import LGBMClassifier

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from foresight.netsim.attackers import GreedyAttacker, PlannerAttacker, RandomAttacker  # noqa: E402
from foresight.netsim.env import Action  # noqa: E402
from foresight.netsim.forecaster import FEATURES, bootstrap_topk, record, topk_accuracy  # noqa: E402
from foresight.netsim.generator import generate  # noqa: E402
from foresight.netsim.learned import LearnedAttacker, PolicyNet  # noqa: E402


def ppo_factory(path: Path):
    net = PolicyNet()
    net.load_state_dict(torch.load(path, map_location="cpu"))
    net.eval()

    def make(seed):
        return LearnedAttacker(net, seed=seed)
    return make


def greedy_scores(df: pd.DataFrame) -> np.ndarray:
    """The greedy attacker's own heuristic, recomputed from the candidate features."""
    kind = np.select([df["a0"] == 1, df["a2"] == 1], [100.0, 50.0], default=0.0)
    zone = 1.0 + 2.0 * df["a5"] + 4.0 * df["a6"] + 5.0 * df["a7"]
    exploit = df["a9"] * 10 * zone - df["a10"] * 5
    return np.where(df["a1"] == 1, exploit, kind + zone)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--train-nets", type=int, default=40)
    ap.add_argument("--test-nets", type=int, default=20)
    ap.add_argument("--episodes", type=int, default=10)
    ap.add_argument("--ppo", default="results/netsim/attacker_v2_round2.pt")
    ap.add_argument("--out", default="results/netsim")
    ap.add_argument("--observe", default="1,0.7,0.5,0.3", help="shares of attacker actions the defender sees")
    args = ap.parse_args()
    t0 = time.time()
    train_nets = [generate(seed=s) for s in range(args.train_nets)]
    test_nets = [generate(seed=1000 + s) for s in range(args.test_nets)]
    seen = [PlannerAttacker, GreedyAttacker]
    rows, sweep = [], []
    clfs = [run_level(float(q), train_nets, test_nets, seen, args, rows, sweep, t0) for q in args.observe.split(",")]
    finish(rows, sweep, clfs[0], args)  # feature importance of the first (full-visibility) model


def run_level(q, train_nets, test_nets, seen, args, rows, sweep, t0):
    train = record(train_nets, seen, args.episodes, seed=0, observe=q)
    train = train[train.groupby("decision")["hit"].transform("first")]
    print(f"observe={q}: train {train['decision'].nunique():,} decisions, {len(train):,} candidates ({time.time()-t0:.0f}s)")
    clf = LGBMClassifier(n_estimators=300, learning_rate=0.05, num_leaves=31, min_child_samples=50,
                         subsample=0.8, subsample_freq=1, colsample_bytree=0.8, random_state=0, verbose=-1)
    clf.fit(train[FEATURES], train["label"])
    tests = {
        "planner (seen type)": [PlannerAttacker],
        "greedy (seen type)": [GreedyAttacker],
        "random (unseen)": [RandomAttacker],
        "PPO-trained attacker (unseen)": [ppo_factory(Path(args.ppo))],
    }
    for name, atk in tests.items():
        te = record(test_nets, atk, args.episodes, seed=1, observe=q)
        te["p_model"] = clf.predict_proba(te[FEATURES])[:, 1]
        te["p_greedy_rule"] = greedy_scores(te)
        te["p_last_host"] = te["same_host_as_last"] + te["host_just_owned"] + 0.5 * te["newly_reachable"]
        te["p_uniform"] = 0.0
        ncand = te.groupby("decision").size().mean()
        nhost = te.groupby("decision")["host"].nunique().mean()
        for col, label in [("p_model", "Foresight next-move model"), ("p_greedy_rule", "Greedy attacker's own rule"),
                           ("p_last_host", "Stay near last host"), ("p_uniform", "Uniform guess")]:
            if col in ("p_model", "p_last_host"):
                lo, hi = bootstrap_topk(te, col, 3, "host")
                sweep.append({"actions seen": f"{q:.0%}", "attacker": name, "forecaster": label,
                              "next host top-3": topk_accuracy(te, col, 3, "host"), "95% CI": f"[{lo:.3f}, {hi:.3f}]",
                              "true move visible": te.groupby("decision")["hit"].first().mean()})
            if q < 1:
                continue
            rows.append({"attacker": name, "forecaster": label,
                         "next action top-1": topk_accuracy(te, col, 1),
                         "next action top-3": topk_accuracy(te, col, 3),
                         "next host top-1": topk_accuracy(te, col, 1, "host"),
                         "next host top-3": topk_accuracy(te, col, 3, "host"),
                         "decisions": te["decision"].nunique(), "avg legal actions": ncand, "avg hosts": nhost})
        print(f"  {name}: done ({time.time()-t0:.0f}s)", flush=True)
    return clf


def finish(rows, sweep, clf, args):
    res = pd.DataFrame(rows)
    sw = pd.DataFrame(sweep)
    out = Path(args.out)
    res.to_csv(out / "next_move.csv", index=False)
    imp = pd.Series(clf.booster_.feature_importance("gain"), index=FEATURES)
    imp = (imp / imp.sum()).sort_values(ascending=False).head(10)
    md = ["# Next-move forecaster: which action and which host does the attacker touch next?", "",
          f"Trained on {args.train_nets} networks x planner+greedy attackers x {args.episodes} intrusions; "
          f"tested on {args.test_nets} new networks. Random and PPO-trained attackers never appear in training.", "",
          "First table: the defender sees every attacker action (upper bound).", "",
          res.to_markdown(index=False, floatfmt=".3f"), "",
          "## Partial telemetry: the defender sees only some attacker actions", "",
          "Model retrained at each visibility level; it ranks moves legal from the state it can infer. "
          "'true move visible' = share of decisions where the attacker's real next move is legal from that "
          "inferred state (otherwise a guaranteed miss). Intervals resample whole intrusions.", "",
          sw.to_markdown(index=False, floatfmt=".3f"), "",
          "## Most important features (share of gain)", "", imp.rename("share").to_frame().to_markdown(floatfmt=".3f"), ""]
    (out / "next_move_summary.md").write_text("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
