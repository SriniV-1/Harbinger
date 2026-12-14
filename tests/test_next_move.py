import pandas as pd

from harbinger.netsim.attackers import GreedyAttacker, PlannerAttacker
from harbinger.netsim.forecaster import FEATURES, record, topk_accuracy
from harbinger.netsim.generator import generate


def test_topk_accuracy_action_and_host():
    d = pd.DataFrame({"decision": [0, 0, 0, 1, 1], "host": [1, 1, 2, 5, 6],
                      "label": [0, 1, 0, 0, 1], "s": [0.9, 0.1, 0.5, 0.8, 0.2]})
    assert topk_accuracy(d, "s", 1) == 0.0
    assert topk_accuracy(d, "s", 2) == 0.5          # decision 1 ok at rank 2; decision 0 needs rank 3
    assert topk_accuracy(d, "s", 1, "host") == 0.5  # host 1 holds the 0.9 candidate and the taken one


def test_record_one_label_per_decision_and_no_future_info():
    nets = [generate(seed=7)]
    df = record(nets, [PlannerAttacker, GreedyAttacker], episodes=2, seed=3)
    assert set(FEATURES) <= set(df.columns)
    assert (df.groupby("decision")["label"].sum() == 1).all()
    assert (df.groupby("decision").size() > 1).all()   # forced moves are skipped
    # Features depend only on the past: the first decision of an intrusion has no "last action".
    first = df[df["decision"] == 0]
    assert (first[["same_host_as_last", "last_dump", "last_exploit", "last_login"]] == 0).all().all()


def test_partial_telemetry_misses_and_full_view_matches():
    from harbinger.netsim.forecaster import bootstrap_topk
    nets = [generate(seed=11)]
    full = record(nets, [PlannerAttacker], episodes=3, seed=5, observe=1.0)
    assert full["hit"].all()
    part = record(nets, [PlannerAttacker], episodes=3, seed=5, observe=0.3)
    assert not part.groupby("decision")["hit"].first().all()      # some true moves are invisible
    assert (part.groupby("decision")["label"].sum() <= 1).all()
    full["s"] = -full["a16"]
    lo, hi = bootstrap_topk(full, "s", 3, n=200)
    acc = topk_accuracy(full, "s", 3, "host")
    assert lo <= acc + 1e-9 and acc <= hi + 1e-9
