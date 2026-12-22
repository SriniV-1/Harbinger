"""Crash-site history: has this function been named in a past crash state?

The crash-site model's own label signal, used as a feature in the past tense. At
cutoff T a crash event (OSS-Fuzz vulnerability, crash frame) counts only if its fix
was committed before T and its OSV record was published before T, the same rule
the fix-history features follow, so nothing from after T enters a row at T.
Frames are matched to functions by short name, as the crash labels are.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..code.graph import short_name
from .features import DAY, DECAY_DAYS

CRASH_HISTORY_COLUMNS = ["crash_hist", "crash_decay", "crash_days_since", "file_crash_fns"]
NEVER = 10_000.0


def crash_history_features(rows: pd.DataFrame, events: pd.DataFrame,
                           decay_days: float = DECAY_DAYS) -> pd.DataFrame:
    """Columns CRASH_HISTORY_COLUMNS for `rows` (one project: cutoff, path, name), index aligned.

    `events`: fix_ts, known_ts (fix commit time and OSV publication time), frame, vuln_id.
    crash_hist: distinct past vulnerabilities with a frame of this name; crash_decay: the
    same, each weighted exp(-age / decay_days); crash_days_since: days since the latest
    such fix (NEVER if none); file_crash_fns: functions in the same file with crash_hist > 0.
    """
    out = pd.DataFrame({"crash_hist": 0.0, "crash_decay": 0.0, "crash_days_since": NEVER,
                        "file_crash_fns": 0.0}, index=rows.index)
    if rows.empty or events.empty:
        return out.astype(np.float32)
    short = rows["name"].map(short_name)
    for t, idx in rows.groupby("cutoff").indices.items():
        e = events[(events["fix_ts"] < t) & (events["known_ts"] < t)]
        if e.empty:
            continue
        age = ((t - e["fix_ts"]) / DAY).to_numpy(float)
        by = (pd.DataFrame({"frame": e["frame"].to_numpy(), "v": e["vuln_id"].to_numpy(),
                            "w": np.exp(-age / decay_days), "age": age})
              .groupby("frame").agg(n=("v", "nunique"), w=("w", "sum"), a=("age", "min")))
        s = short.iloc[idx]
        lab = rows.index[idx]
        n = s.map(by["n"]).fillna(0.0).to_numpy()
        out.loc[lab, "crash_hist"] = n
        out.loc[lab, "crash_decay"] = s.map(by["w"]).fillna(0.0).to_numpy()
        out.loc[lab, "crash_days_since"] = s.map(by["a"]).fillna(NEVER).to_numpy()
        out.loc[lab, "file_crash_fns"] = (pd.Series(n > 0, index=rows["path"].iloc[idx].to_numpy())
                                          .groupby(level=0).transform("sum").to_numpy())
    return out.astype(np.float32)
