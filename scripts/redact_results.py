"""Rewrite committed rediscovery results so they name only crashes already public in OSV.

Any other crash (one that might be an unreported bug) becomes an opaque "unlisted-<hash>" id,
the same id fuzz_rediscovery.py now writes, so counts and repeat sightings survive.

  python scripts/redact_results.py results/fuzz/rediscovery/*.csv
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from harbinger.code.graph import short_name  # noqa: E402
from scripts import fuzz_rediscovery as fr  # noqa: E402

PROJECTS = {"Little-CMS": "mm2/Little-CMS", "harfbuzz": "harfbuzz/harfbuzz"}


def redact_file(path: Path) -> int:
    name = path.stem.removesuffix("_ci").removesuffix("_loop")
    fr.KNOWN[:] = [[short_name(f) for f in x] for x in fr.bugs_for(PROJECTS[name], one_per_version=False).frames]
    d = pd.read_csv(path)
    changed = 0
    if "other_crashes" in d:
        def other(s):
            if not isinstance(s, str) or not s:
                return s
            out = []
            for k in s.split("; "):
                out.append(k if k.startswith("unlisted-") else
                           fr.public_label(SimpleNamespace(kind="", frames=k.split(" <- "))))
            return "; ".join(out)
        new = d["other_crashes"].map(other)
        changed += int((new.fillna("") != d["other_crashes"].fillna("")).sum())
        d["other_crashes"] = new
    if "crash_log" in d:
        def log(s):
            if not isinstance(s, str) or not s.startswith("["):
                return s
            out = []
            for t, kind, frames in json.loads(s):
                lab = frames[0] if frames and str(frames[0]).startswith("unlisted-") else \
                    fr.public_label(SimpleNamespace(kind=kind, frames=frames))
                out.append([t, kind, frames if not lab.startswith("unlisted-") else [lab]])
            return json.dumps(out)
        new = d["crash_log"].map(log)
        changed += int((new.fillna("") != d["crash_log"].fillna("")).sum())
        d["crash_log"] = new
    d.to_csv(path, index=False)
    return changed


if __name__ == "__main__":
    for p in sys.argv[1:]:
        print(p, redact_file(Path(p)), "cells redacted")
