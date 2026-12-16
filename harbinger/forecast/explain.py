"""Plain-English reasons for a function-level forecast.

The backtest stores TreeSHAP contributions (log-odds) per feature for the functions shown in
the app. This module turns (feature, value, contribution) into a sentence a reader can check
against the code, e.g. "3 earlier security fixes in this function (raises risk)".
"""

from __future__ import annotations

import math

# feature -> (template for the value, short noun phrase). {v} is the formatted value.
_PLAIN: dict[str, str] = {
    "loc": "{v} lines long",
    "n_params": "{v} parameters",
    "cyclomatic": "{v} decision points (ifs, loops, cases)",
    "max_nesting": "logic nested {v} levels deep",
    "n_loops": "{v} loops",
    "n_calls": "{v} calls",
    "n_mem_calls": "{v} memory calls (memcpy, malloc, ...)",
    "n_subscripts": "{v} array indexing expressions",
    "n_ptr_ops": "{v} pointer operations",
    "n_casts": "{v} casts",
    "n_gotos": "{v} gotos",
    "is_static": "static function: {b}",
    "n_subscripts_per_loc": "array indexing per line {v}",
    "n_ptr_ops_per_loc": "pointer operations per line {v}",
    "n_mem_calls_per_loc": "memory calls per line {v}",
    "n_casts_per_loc": "casts per line {v}",
    "n_calls_per_loc": "calls per line {v}",
    "fan_in": "called from {v} places",
    "fan_out": "calls {v} other functions",
    "unresolved_calls": "{v} calls through pointers or macros",
    "pagerank": "how central it is in the program (score {v})",
    "fuzz_reachable": "reachable by automated security tests: {b}",
    "fuzz_dist": "{v} steps away from where automated tests feed in data",
    "fuzz_entries_reaching": "reached by {v} automated tests",
    "proj_has_harness": "project has fuzz harnesses: {b}",
    "fn_sec_fixes_all": "{v} earlier security fixes in this function",
    "fn_sec_decay": "recent security fixes in this function (recency score {v})",
    "name_sec_fixes_all": "{v} earlier security fixes in functions of the same name",
    "fn_days_since_fix": "{v} days since this function's last security fix",
    "fns_in_file": "{v} functions in its file",
    "f_n_commits_all": "its file was changed {v} times",
    "f_n_commits_365": "its file was changed {v} times in the past year",
    "f_n_commits_90": "its file was changed {v} times in the past 90 days",
    "f_n_authors_all": "{v} people have edited the file",
    "f_n_authors_365": "{v} people edited the file in the past year",
    "f_age_days": "file is {v} days old",
    "f_days_since_last": "{v} days since the file last changed",
    "f_sec_fixes_all": "{v} security fixes in the file",
    "f_sec_fixes_365": "{v} security fixes in the file in the past year",
    "f_sec_decay": "recent security fixes in its file (recency score {v})",
    "f_dir_sec_decay": "recent security fixes in its folder (recency score {v})",
    "f_dir_commits_365": "{v} changes in its folder in the past year",
    "f_proj_sec_365": "{v} security fixes in the project in the past year",
    "f_proj_files": "project has {v} files",
    "f_proj_commits_365": "{v} project commits in the past year",
    "f_path_depth": "path depth {v}",
    "f_is_header": "in a header file: {b}",
    "f_kw_parse": "file name suggests parsing: {b}",
    "f_kw_decode": "file name suggests decoding: {b}",
    "f_kw_format": "file name suggests a file format: {b}",
    "f_kw_net": "file name suggests networking: {b}",
    "f_kw_mem": "file name suggests memory handling: {b}",
    "f_kw_read": "file name suggests reading input: {b}",
    "hop2_size": "{v} functions within two calls",
}
_PCT = {"pct_fn_": "function", "f_pct_": "file"}
_PCT_NOUN = {"loc": "length", "cyclomatic": "complexity", "fan_in": "number of callers",
             "pagerank": "call-graph centrality", "n_subscripts": "array indexing", "n_ptr_ops": "pointer operations",
             "n_commits_365": "commits in the past year", "n_commits_all": "total commits",
             "sec_decay": "recent security fixes", "dir_sec_decay": "recent security fixes in its directory",
             "dir_commits_365": "directory activity in the past year", "n_authors_365": "authors in the past year",
             "age_days": "age", "days_since_last": "time since its last change"}
_NEIGHBOR = {"callee": "Code it uses", "caller": "Code that uses it", "hop2": "Nearby code"}


def _fmt(v: float) -> str:
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "unknown"
    if abs(v - round(v)) < 1e-9 and abs(v) < 1e7:
        return f"{int(round(v)):,}"
    return f"{v:.2f}" if abs(v) < 100 else f"{v:,.0f}"


def describe(feature: str, value: float) -> str:
    """One readable phrase for a feature and its value."""
    b = "yes" if value and value > 0 else "no"
    if feature in ("f_days_since_last", "fn_days_since_fix") and value is not None and 0 <= value < 1:
        return "file changed within the last day" if feature == "f_days_since_last" else "security fix within the last day"
    if feature in _PLAIN:
        v = _fmt(round(value)) if "days" in feature and value is not None and not math.isnan(value) else _fmt(value)
        return _PLAIN[feature].format(v=v, b=b)
    for pre, what in _PCT.items():
        if feature.startswith(pre):
            base = feature[len(pre):]
            inner = _PCT_NOUN.get(base, base.replace("_", " "))
            return f"{what} ranks in the top {max(1, round(100 * (1 - value)))}% of the project for: {inner}"
    for pre, what in _NEIGHBOR.items():
        if feature.startswith(pre + "_"):
            stat, base = feature[len(pre) + 1:].split("_", 1)
            tmpl = _PLAIN.get(base, base.replace("_", " ") + " {v}")
            inner = tmpl.format(v=_fmt(value), b=b).replace("this function", "it").replace("its file", "their files")
            return f"{what} ({'average' if stat == 'mean' else 'the riskiest piece'}): {inner}"
    return f"{feature.replace('_', ' ')} = {_fmt(value)}"


# Same value for every function in a project, so they shift the whole project up or down but
# never explain why one function outranks another inside it (rankings are within project).
PROJECT_WIDE = {"f_proj_sec_365", "f_proj_files", "f_proj_commits_365", "proj_has_harness"}


def reasons(why: list | None, n: int = 4) -> list[dict]:
    """Top-n within-project reasons as {text, up, weight}; weight is the share of their |contribution|."""
    # Also drop "nothing here raised the risk" (a zero value pushing the score up): true in the model's
    # terms, but it reads as a contradiction to anyone without the math.
    why = [w for w in (why or []) if w[0] not in PROJECT_WIDE and not (w[2] > 0 and not w[1])]
    if not why:
        return []
    total = sum(abs(c) for _, _, c in why) or 1.0
    return [{"text": describe(f, v), "up": c > 0, "weight": round(abs(c) / total, 3), "feature": f}
            for f, v, c in why[:n]]
