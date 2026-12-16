"""Point-in-time fuzzing coverage per function, from OSS-Fuzz's public Fuzz Introspector reports.

OSS-Fuzz publishes, per project and day, a Fuzz Introspector report whose all_functions.js lists
every function with the share of its lines the project's own fuzzers executed that day, how many
fuzzers reach it statically, and how much complexity behind it is still undiscovered. Reports go
back to about 2023. Using the report dated on or before a forecast cutoff is not leakage: it was
public on that day.

This turns OSS-Fuzz's continuous fuzzing into a sensor Harbinger reads without running a fuzzer:
which code the fuzzers already exercise, which they reach but barely cover, and which just
became covered (the exploration frontier, where new crashes tend to appear).
"""
from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

import pandas as pd

BASE = "https://storage.googleapis.com/oss-fuzz-introspector/{project}/inspector-report/{day}/all_functions.js"
COLUMNS = ["file", "name", "lines_hit_pct", "runtime_hit", "reached_by_fuzzers", "undiscovered_complexity",
           "cyclomatic", "call_depth"]
_NAME = re.compile(r"<code[^>]*>\s*(.*?)\s*</code>", re.S)
_LEAD_INT = re.compile(r"^\s*(\d+)")


def _num(v) -> float:
    if isinstance(v, (int, float)):
        return float(v)
    m = re.match(r"\s*([0-9.]+)", str(v))
    return float(m.group(1)) if m else float("nan")


def parse_all_functions(text: str) -> pd.DataFrame:
    """Rows of all_functions.js -> tidy per-function coverage table."""
    start = text.index("[")
    rows = json.loads(text[start:].rstrip().rstrip(";"))
    out = []
    for r in rows:
        m = _NAME.search(str(r.get("Func name", "")))
        name = m.group(1).strip() if m else str(r.get("Func name", "")).strip()
        reached = _LEAD_INT.match(str(r.get("Reached by Fuzzers", "")))
        out.append((str(r.get("Functions filename", "")), name, _num(r.get("Func lines hit %", "nan")),
                    str(r.get("Fuzzers runtime hit", "")).strip().lower() == "yes",
                    int(reached.group(1)) if reached else 0, _num(r.get("Undiscovered complexity", 0)),
                    _num(r.get("Cyclomatic complexity", 0)), _num(r.get("Function call depth", 0))))
    return pd.DataFrame(out, columns=COLUMNS)


def fetch(project: str, day: pd.Timestamp, cache: Path, lookback_days: int = 14) -> tuple[pd.DataFrame, str | None]:
    """Coverage table from the newest report on or before `day` (searching back `lookback_days`).
    Cached per (project, day). Returns (table, report date) or (empty, None)."""
    slot = cache / "introspector" / project / f"{day:%Y%m%d}.pkl"
    if slot.exists():
        return pd.read_pickle(slot)
    result = (pd.DataFrame(columns=COLUMNS), None)
    for back in range(lookback_days + 1):
        d = day - pd.Timedelta(days=back)
        url = BASE.format(project=project, day=f"{d:%Y%m%d}")
        try:
            with urllib.request.urlopen(url, timeout=60) as resp:
                result = (parse_all_functions(resp.read().decode("utf-8", "replace")), f"{d:%Y-%m-%d}")
            break
        except urllib.error.HTTPError as e:
            if e.code != 404:
                time.sleep(2)
        except (urllib.error.URLError, TimeoutError, ValueError):
            time.sleep(2)
    slot.parent.mkdir(parents=True, exist_ok=True)
    pd.to_pickle(result, slot)
    return result


def _strip_brackets(s: str, open_: str, close: str) -> str:
    out, depth = [], 0
    for ch in s:
        if ch == open_:
            depth += 1
        elif ch == close and depth:
            depth -= 1
        elif not depth:
            out.append(ch)
    return "".join(out)


def short_name(name: str) -> str:
    """Comparable function name: C++ report names like
    'OT::Glyph*hb_ctx_t::start_embed<OT::Glyph>(OT::Glyphconst*)const' and inventory names like
    'hb_ctx_t::start_embed' both become 'hb_ctx_t::start_embed' (parameters, template arguments
    and a glued-on return type dropped; at most the enclosing class kept)."""
    s = _strip_brackets(_strip_brackets(str(name), "(", ")"), "<", ">")
    s = re.sub(r"(?:const|volatile|noexcept|&)+$", "", s)  # cv/ref qualifiers glued after params
    s = re.split(r"[*&\s]", s.strip("*& "))[-1] if re.search(r"[*&\s]", s.strip("*& ")) else s
    parts = [p for p in s.split("::") if p]
    return "::".join(parts[-2:]) if parts else s


def _path_key(paths: pd.Series) -> pd.Series:
    # Reports use /src/<project>/... (sometimes behind /work/build/../..); inventories are repo-relative.
    return paths.astype(str).str.replace(r"^.*?/src/[^/]+/", "", regex=True)


def coverage_features(inv: pd.DataFrame, now: pd.DataFrame, before: pd.DataFrame) -> pd.DataFrame:
    """Join coverage at the cutoff (`now`) and 90 days earlier (`before`) onto an inventory with
    columns path, name. Overloads and template instances sharing a key are merged (max)."""
    def key(df, path_col):
        return _path_key(df[path_col]) + "::" + df["name"].map(short_name)

    out = pd.DataFrame(index=inv.index)
    k_inv = key(inv, "path")
    for tag, cov in (("now", now), ("before", before)):
        if cov is None or cov.empty:
            for c in ("hit", "runtime", "reached", "undiscovered"):
                out[f"cov_{c}_{tag}"] = float("nan")
            continue
        c = (cov.assign(k=key(cov, "file"), runtime_hit=cov["runtime_hit"].astype(float))
               .groupby("k")[["lines_hit_pct", "runtime_hit", "reached_by_fuzzers", "undiscovered_complexity"]].max())
        out[f"cov_hit_{tag}"] = k_inv.map(c["lines_hit_pct"]).astype(float)
        out[f"cov_runtime_{tag}"] = k_inv.map(c["runtime_hit"]).astype(float)
        out[f"cov_reached_{tag}"] = k_inv.map(c["reached_by_fuzzers"]).astype(float)
        out[f"cov_undiscovered_{tag}"] = k_inv.map(c["undiscovered_complexity"]).astype(float)
    out["cov_hit_delta"] = out["cov_hit_now"] - out["cov_hit_before"]
    out["cov_newly_hit"] = ((out["cov_runtime_now"] == 1) & (out["cov_runtime_before"] == 0)).astype(float)
    out["cov_known"] = out["cov_hit_now"].notna().astype(float)
    return out


COVERAGE_COLUMNS = ["cov_hit_now", "cov_runtime_now", "cov_reached_now", "cov_undiscovered_now",
                    "cov_hit_before", "cov_runtime_before", "cov_reached_before", "cov_undiscovered_before",
                    "cov_hit_delta", "cov_newly_hit", "cov_known"]


def attach_coverage(d: pd.DataFrame, url: str, names: dict[str, str], cache: Path,
                    since: str = "2023-01-01") -> pd.DataFrame:
    """Add COVERAGE_COLUMNS to a project's function rows (all cutoffs). Cutoffs before `since`, or
    with no report, get NaN (no report existed then), which the tree model treats as missing."""
    proj = names.get(url.lower().rstrip("/"))
    parts = []
    for t, rows in d.groupby("cutoff", sort=False):
        t = pd.Timestamp(t)
        t = t.tz_convert(None) if t.tzinfo else t  # cache keys and report dates are UTC days
        now = before = None
        if proj and t >= pd.Timestamp(since):
            now = fetch(proj, t, cache)[0]
            before = fetch(proj, t - pd.Timedelta(days=90), cache)[0]
        parts.append(coverage_features(rows[["path", "name"]], now, before))
    cov = pd.concat(parts).reindex(d.index)
    return pd.concat([d, cov[COVERAGE_COLUMNS].astype("float32")], axis=1)
