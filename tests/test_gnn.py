import numpy as np
import pandas as pd

from harbinger.models.gnn import Scaler, predict, to_graph, train


def test_gnn_learns_signal_carried_by_a_neighbor():
    # Positives are the callees of "hot" callers; their own features are noise.
    rng = np.random.default_rng(0)
    graphs = []
    for _ in range(12):
        n = 200
        x = rng.normal(size=(n, 3))
        hot = rng.random(n) < 0.1
        x[:, 0] = hot * 3.0
        callers = np.flatnonzero(hot)
        callee = rng.integers(0, n, size=len(callers))
        y = np.zeros(n)
        y[callee] = 1
        y[hot] = 0
        rows = pd.DataFrame(x, columns=["a", "b", "c"]).assign(label=y)
        graphs.append((rows, np.stack([callers, callee], 1)))
    sc = Scaler().fit(np.concatenate([r[["a", "b", "c"]].to_numpy() for r, _ in graphs]))
    data = [to_graph(r, e, ["a", "b", "c"], sc) for r, e in graphs]
    model = train(data[:10], 3, epochs=30, pos_weight=10.0)
    p = np.concatenate([predict(model, g) for g in data[10:]])
    y = np.concatenate([g.y.numpy() for g in data[10:]])
    assert p[y == 1].mean() > 2 * p[y == 0].mean()
