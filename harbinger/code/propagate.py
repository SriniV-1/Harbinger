"""Neighbor-feature propagation over the call graph.

For each function, summarize what its callers and callees look like (mean and
max of a few risk signals, one and two hops). Gradient-boosted trees can then
use graph context directly; on tabular node features this usually beats an
end-to-end GNN.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix

PROPAGATE = ["fn_sec_decay", "fn_sec_fixes_all", "n_mem_calls", "n_subscripts", "cyclomatic",
             "fuzz_reachable", "f_sec_decay", "f_n_commits_365"]


def _adj(edges: np.ndarray, n: int) -> csr_matrix:
    if len(edges) == 0:
        return csr_matrix((n, n))
    return csr_matrix((np.ones(len(edges)), (edges[:, 0], edges[:, 1])), shape=(n, n))


def _mean_max(adj: csr_matrix, x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    deg = np.asarray(adj.sum(axis=1)).ravel()
    mean = (adj @ x) / np.maximum(deg, 1)[:, None]
    mx = np.zeros_like(x)
    indptr, idx = adj.indptr, adj.indices
    for i in range(adj.shape[0]):
        nb = idx[indptr[i]:indptr[i + 1]]
        if len(nb):
            mx[i] = x[nb].max(axis=0)
    return mean, mx


def propagated_features(rows: pd.DataFrame, edges: np.ndarray, cols: list[str] = PROPAGATE) -> pd.DataFrame:
    """Columns callee_{mean,max}_c, caller_{mean,max}_c, hop2_mean_c for each c in cols."""
    n = len(rows)
    x = rows[cols].to_numpy(np.float64)
    down = _adj(np.asarray(edges).reshape(-1, 2), n)      # i -> callees
    up = down.T.tocsr()                                    # i -> callers
    out = {}
    for name, a in (("callee", down), ("caller", up)):
        mean, mx = _mean_max(a, x)
        for j, c in enumerate(cols):
            out[f"{name}_mean_{c}"] = mean[:, j]
            out[f"{name}_max_{c}"] = mx[:, j]
    both = ((down + up) > 0).astype(np.float64)
    two = both @ both
    two.setdiag(0)
    two.eliminate_zeros()
    two.data[:] = 1.0
    deg2 = np.asarray(two.sum(axis=1)).ravel()
    m2 = (two @ x) / np.maximum(deg2, 1)[:, None]
    for j, c in enumerate(cols):
        out[f"hop2_mean_{c}"] = m2[:, j]
    out["hop2_size"] = deg2
    return pd.DataFrame(out, index=rows.index).astype(np.float32)


PROPAGATED_COLUMNS = (
    [f"{d}_{s}_{c}" for d in ("callee", "caller") for c in PROPAGATE for s in ("mean", "max")]
    + [f"hop2_mean_{c}" for c in PROPAGATE] + ["hop2_size"]
)
