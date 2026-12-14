"""File-level features for forecasting where the next security fix will land.

Every feature at cutoff T uses only information available before T:
commits dated before T, and security fixes whose OSV record was published
before T. `tests/test_leakage.py` enforces this.
"""

from __future__ import annotations

import re

import numpy as np
import pandas as pd

DAY = pd.Timedelta(days=1)
DECAY_DAYS = 180.0

# Path keywords that tend to mark attack surface: parsers, decoders, codecs, protocols.
KEYWORDS = {
    "kw_parse": r"pars|lex|token|scan",
    "kw_decode": r"decod|demux|unpack|inflat|decompress",
    "kw_format": r"xml|json|yaml|html|pdf|font|image|img|png|jpe?g|gif|tiff|bmp|exr|dwg|mp4|isom|avc|hevc|h26",
    "kw_net": r"net|packet|proto|dissect|socket|http|dns|tls|ssl",
    "kw_mem": r"alloc|mem|buf|str|vector|array",
    "kw_read": r"read|load|input|import",
}

FEATURE_COLUMNS = [
    "n_commits_all", "n_commits_365", "n_commits_90", "n_authors_all", "n_authors_365",
    "age_days", "days_since_last", "sec_fixes_all", "sec_fixes_365", "sec_decay",
    "dir_sec_decay", "dir_commits_365", "proj_sec_365", "proj_files", "proj_commits_365",
    "path_depth", "is_header", *KEYWORDS,
]

# Within-project percentile versions: a defender ranks files inside one codebase,
# so "busier than 90% of this project's files" matters more than raw counts.
RELATIVE = ["n_commits_365", "n_commits_all", "sec_decay", "dir_sec_decay",
            "dir_commits_365", "n_authors_365", "age_days", "days_since_last"]
FEATURE_COLUMNS += [f"pct_{c}" for c in RELATIVE]


def build_features(
    log: pd.DataFrame,
    fixes: pd.DataFrame,
    files_t: list[str],
    cutoff: pd.Timestamp,
    horizon_days: int = 90,
) -> pd.DataFrame:
    """Return one row per file in `files_t` with features and a 0/1 `label`.

    log:   sha, ts, author, file           (all commits, any date)
    fixes: sha, fix_ts, known_ts, file     (security-fix commits, one row per file)
    """
    files = pd.DataFrame({"file": sorted(set(files_t))})
    if files.empty:
        return files.assign(**{c: [] for c in FEATURE_COLUMNS}, label=[])

    past = log[(log["ts"] < cutoff) & log["file"].isin(files["file"])]
    age = (cutoff - past["ts"]) / DAY
    past = past.assign(age=age)
    g = past.groupby("file")
    y1 = past[past["age"] <= 365].groupby("file")
    feats = pd.DataFrame({
        "n_commits_all": g["sha"].nunique(),
        "n_commits_365": y1["sha"].nunique(),
        "n_commits_90": past[past["age"] <= 90].groupby("file")["sha"].nunique(),
        "n_authors_all": g["author"].nunique(),
        "n_authors_365": y1["author"].nunique(),
        "age_days": g["age"].max(),
        "days_since_last": g["age"].min(),
    })

    known = fixes[(fixes["known_ts"] < cutoff) & (fixes["fix_ts"] < cutoff)]
    fage = (cutoff - known["fix_ts"]) / DAY
    known = known.assign(fage=fage, w=np.exp(-fage / DECAY_DAYS))
    kg = known.groupby("file")
    sec = pd.DataFrame({
        "sec_fixes_all": kg["sha"].nunique(),
        "sec_fixes_365": known[known["fage"] <= 365].groupby("file")["sha"].nunique(),
        "sec_decay": kg["w"].sum(),
    })

    out = files.set_index("file").join(feats).join(sec)
    zero_cols = ["n_commits_all", "n_commits_365", "n_commits_90", "n_authors_all",
                 "n_authors_365", "sec_fixes_all", "sec_fixes_365", "sec_decay"]
    out[zero_cols] = out[zero_cols].fillna(0.0)
    out["age_days"] = out["age_days"].fillna(0.0)
    out["days_since_last"] = out["days_since_last"].fillna(out["age_days"].max() + 1)

    # Directory-level signals: security history and activity of sibling files.
    out["dir"] = [f.rsplit("/", 1)[0] if "/" in f else "" for f in out.index]
    dir_sec = out.groupby("dir")["sec_decay"].transform("sum") - out["sec_decay"]
    dir_act = out.groupby("dir")["n_commits_365"].transform("sum") - out["n_commits_365"]
    out["dir_sec_decay"] = dir_sec
    out["dir_commits_365"] = dir_act

    recent_fix = known[(cutoff - known["fix_ts"]) / DAY <= 365]
    out["proj_sec_365"] = recent_fix["sha"].nunique()
    out["proj_files"] = len(out)
    out["proj_commits_365"] = past.loc[(cutoff - past["ts"]) / DAY <= 365, "sha"].nunique()

    out["path_depth"] = [f.count("/") for f in out.index]
    out["is_header"] = [int(f.rsplit(".", 1)[-1].lower() in {"h", "hh", "hpp", "hxx"}) for f in out.index]
    lower = [f.lower() for f in out.index]
    for name, pattern in KEYWORDS.items():
        rx = re.compile(pattern)
        out[name] = [int(bool(rx.search(f))) for f in lower]

    for c in RELATIVE:
        out[f"pct_{c}"] = out[c].rank(pct=True)

    window_end = cutoff + pd.Timedelta(days=horizon_days)
    future = fixes[(fixes["fix_ts"] >= cutoff) & (fixes["fix_ts"] < window_end)]
    out["label"] = out.index.isin(set(future["file"])).astype(int)

    return out.drop(columns="dir").reset_index()
