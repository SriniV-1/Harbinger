"""Call graph over a function inventory, and graph features per function.

Calls are resolved by name (tree-sitter gives syntax, not types): a callee name
links to the definitions with that short name, preferring the caller's own file,
then its directory, then any (capped, so very common names do not fan out).
Fuzz harness entry points (LLVMFuzzerTestOneInput) seed reachability: how many
calls separate a function from attacker-controlled input.
"""
from __future__ import annotations

from collections import defaultdict

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import shortest_path

FUZZ_ENTRY = "LLVMFuzzerTestOneInput"
MAX_TARGETS = 3


def short_name(name: str) -> str:
    return name.rsplit("::", 1)[-1]


def build_edges(inv: pd.DataFrame) -> np.ndarray:
    """Directed caller->callee edges as an (m, 2) array of row positions in `inv`."""
    by_name: dict[str, list[int]] = defaultdict(list)
    names = inv["name"].map(short_name).to_numpy()
    paths = inv["path"].to_numpy()
    dirs = np.array([p.rsplit("/", 1)[0] if "/" in p else "" for p in paths])
    for i, n in enumerate(names):
        by_name[n].append(i)
    edges = []
    for i, callees in enumerate(inv["callees"]):
        for c in callees:
            targets = by_name.get(c)
            if not targets:
                continue
            if len(targets) > 1:
                same_file = [t for t in targets if paths[t] == paths[i]]
                same_dir = [t for t in targets if dirs[t] == dirs[i]]
                targets = same_file or same_dir or targets[:MAX_TARGETS]
            edges.extend((i, t) for t in targets if t != i)
    return np.array(edges, dtype=np.int64).reshape(-1, 2)


def _pagerank(adj: csr_matrix, damping: float = 0.85, iters: int = 50) -> np.ndarray:
    n = adj.shape[0]
    out_deg = np.asarray(adj.sum(axis=1)).ravel()
    inv_out = np.divide(1.0, out_deg, out=np.zeros(n), where=out_deg > 0)
    at = adj.T.tocsr()
    r = np.full(n, 1.0 / n)
    for _ in range(iters):
        dangling = r[out_deg == 0].sum()
        r = (1 - damping) / n + damping * (at @ (r * inv_out) + dangling / n)
    return r * n  # 1.0 = average


GRAPH_FEATURES = [
    "fan_in", "fan_out", "unresolved_calls", "pagerank",
    "fuzz_reachable", "fuzz_dist", "fuzz_entries_reaching", "proj_has_harness",
]


def graph_features(inv: pd.DataFrame, edges: np.ndarray | None = None) -> pd.DataFrame:
    """Per-function graph features aligned with `inv` rows."""
    n = len(inv)
    if edges is None:
        edges = build_edges(inv)
    adj = csr_matrix((np.ones(len(edges)), (edges[:, 0], edges[:, 1])), shape=(n, n))
    adj.data[:] = 1.0  # collapse duplicate edges
    fan_out = np.diff(adj.indptr)
    fan_in = np.bincount(adj.indices, minlength=n)
    n_callees = inv["callees"].map(len).to_numpy()
    resolved_names = np.zeros(n, dtype=int)
    if len(edges):
        # distinct callee names resolved per caller
        names = inv["name"].map(short_name).to_numpy()
        pairs = pd.DataFrame({"src": edges[:, 0], "dst": names[edges[:, 1]]}).drop_duplicates()
        resolved_names = np.bincount(pairs["src"], minlength=n)
    entries = np.flatnonzero((inv["name"].map(short_name) == FUZZ_ENTRY).to_numpy())
    if len(entries):
        dist = shortest_path(adj, directed=True, unweighted=True, indices=entries)
        dist = np.atleast_2d(dist)
        min_dist = dist.min(axis=0)
        n_reach = np.isfinite(dist).sum(axis=0)
    else:
        min_dist, n_reach = np.full(n, np.inf), np.zeros(n, dtype=int)
    reachable = np.isfinite(min_dist)
    return pd.DataFrame({
        "fan_in": fan_in,
        "fan_out": fan_out,
        "unresolved_calls": np.maximum(n_callees - resolved_names, 0),
        "pagerank": _pagerank(adj) if n else np.zeros(0),
        "fuzz_reachable": reachable.astype(int),
        "fuzz_dist": np.where(reachable, min_dist, -1).astype(int),
        "fuzz_entries_reaching": n_reach.astype(int),
        "proj_has_harness": int(len(entries) > 0),
    }, index=inv.index)
