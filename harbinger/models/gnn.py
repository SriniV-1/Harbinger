"""Graph neural network over per-snapshot call graphs.

Each (project, cutoff) snapshot is one graph: nodes are functions, edges are
resolved calls. Messages flow both ways with separate weights (what a function
calls, and who calls it), so risk can propagate from input-handling callers
into the helpers they lean on. Trained full-batch per graph on CPU.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import torch
from torch import nn
from torch_geometric.data import Data
from torch_geometric.nn import SAGEConv


class Scaler:
    """Signed log1p, then standardize with training-set statistics."""

    def fit(self, x: np.ndarray) -> "Scaler":
        z = np.sign(x) * np.log1p(np.abs(x))
        self.mean, self.std = z.mean(0), z.std(0) + 1e-6
        return self

    def transform(self, x: np.ndarray) -> np.ndarray:
        z = np.sign(x) * np.log1p(np.abs(x))
        return np.nan_to_num((z - self.mean) / self.std).astype(np.float32)


def to_graph(rows: pd.DataFrame, edges: np.ndarray, cols: list[str], scaler: Scaler) -> Data:
    x = torch.from_numpy(scaler.transform(rows[cols].to_numpy(np.float64)))
    ei = torch.from_numpy(np.asarray(edges, dtype=np.int64).reshape(-1, 2).T.copy())
    y = torch.from_numpy(rows["label"].to_numpy(np.float32))
    return Data(x=x, edge_index=ei, y=y)


class CallGraphNet(nn.Module):
    def __init__(self, n_in: int, hidden: int = 64, layers: int = 2, dropout: float = 0.2):
        super().__init__()
        self.inp = nn.Sequential(nn.Linear(n_in, hidden), nn.ReLU(), nn.Linear(hidden, hidden))
        self.self_lin = nn.ModuleList(nn.Linear(hidden, hidden) for _ in range(layers))
        self.to_callees = nn.ModuleList(SAGEConv(hidden, hidden, aggr="mean") for _ in range(layers))
        self.to_callers = nn.ModuleList(SAGEConv(hidden, hidden, aggr="mean") for _ in range(layers))
        self.norm = nn.ModuleList(nn.LayerNorm(hidden) for _ in range(layers))
        self.drop = nn.Dropout(dropout)
        self.out = nn.Linear(hidden * 2, 1)

    def forward(self, x: torch.Tensor, edge_index: torch.Tensor) -> torch.Tensor:
        h0 = self.inp(x)
        h = h0
        rev = edge_index.flip(0)
        for lin, down, up, norm in zip(self.self_lin, self.to_callees, self.to_callers, self.norm):
            # edge (caller -> callee): SAGEConv aggregates sources into targets
            m = lin(h) + down(h, edge_index) + up(h, rev)
            h = h + self.drop(torch.relu(norm(m)))
        return self.out(torch.cat([h0, h], dim=1)).squeeze(-1)


def train(graphs: list[Data], n_in: int, epochs: int = 15, lr: float = 3e-3, pos_weight: float = 30.0,
          seed: int = 0, hidden: int = 64) -> CallGraphNet:
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    model = CallGraphNet(n_in, hidden)
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-4)
    loss_fn = nn.BCEWithLogitsLoss(pos_weight=torch.tensor(pos_weight))
    useful = [g for g in graphs if g.y.sum() > 0]  # graphs with no positive only teach "all zero"
    others = [g for g in graphs if g.y.sum() == 0]
    for _ in range(epochs):
        model.train()
        pick = rng.choice(len(others), size=min(len(others), len(useful)), replace=False) if others else []
        batch = useful + [others[j] for j in pick]
        for i in rng.permutation(len(batch)):
            g = batch[i]
            opt.zero_grad()
            loss = loss_fn(model(g.x, g.edge_index), g.y)
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
    return model


@torch.no_grad()
def predict(model: CallGraphNet, g: Data) -> np.ndarray:
    model.eval()
    return torch.sigmoid(model(g.x, g.edge_index)).numpy()
