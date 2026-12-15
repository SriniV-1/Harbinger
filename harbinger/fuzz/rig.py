"""Forecast-guided fuzzing rig: build a project's libFuzzer harnesses with
sanitizers from a small recipe, then spend a time budget on the forecast's
targets with libFuzzer's -focus_function, and triage what crashes.

Nothing here reports anything anywhere: crashes stay in the output directory
for a human to review.
"""
from __future__ import annotations

import glob
import os
import shlex
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from .triage import Crash, dedupe, parse_report

SAN_FLAGS = ["-O1", "-g", "-fno-omit-frame-pointer", "-fsanitize=address,undefined",
             "-fno-sanitize-recover=undefined"]


@dataclass
class Recipe:
    project: str
    repo: str
    oss_fuzz_project: str
    library_sources: list[str]
    include_dirs: list[str]
    harnesses: list[str]
    defines: list[str] = field(default_factory=list)
    dictionary: str | None = None
    link_flags: list[str] = field(default_factory=list)

    @classmethod
    def load(cls, path: Path) -> "Recipe":
        return cls(**yaml.safe_load(Path(path).read_text()))


def compile_commands(r: Recipe, src: Path, harness_dir: Path, build: Path, cc: str = "clang",
                     cxx: str = "clang++") -> list[list[str]]:
    """clang commands: every library source to an object, then one link per harness."""
    inc = [f"-I{src / d}" for d in r.include_dirs] + [f"-D{d}" for d in r.defines]
    cmds, objs = [], []
    for pattern in r.library_sources:
        for c in sorted(glob.glob(str(src / pattern))):
            o = build / "obj" / (Path(c).stem + ".o")
            comp = cxx if c.endswith((".cc", ".cpp", ".cxx")) else cc
            cmds.append([comp, *SAN_FLAGS, "-fsanitize=fuzzer-no-link", *inc, "-c", c, "-o", str(o)])
            objs.append(str(o))
    for h in r.harnesses:
        hs = next(iter(sorted(glob.glob(str(harness_dir / f"{h}.c*")))), str(harness_dir / f"{h}.c"))
        comp = cxx if hs.endswith((".cc", ".cpp", ".cxx")) else cc
        cmds.append([comp, *SAN_FLAGS, "-fsanitize=fuzzer", *inc, hs, *objs, *r.link_flags,
                     "-o", str(build / "bin" / h)])
    return cmds


def build(r: Recipe, src: Path, harness_dir: Path, out: Path, jobs: int = 4) -> list[Path]:
    (out / "obj").mkdir(parents=True, exist_ok=True)
    (out / "bin").mkdir(parents=True, exist_ok=True)
    cmds = compile_commands(r, src, harness_dir, out)
    n_lib = len(cmds) - len(r.harnesses)
    running: list[subprocess.Popen] = []
    for c in cmds[:n_lib]:
        running.append(subprocess.Popen(c))
        if len(running) >= jobs:
            running.pop(0).wait()
    for p in running:
        p.wait()
    for c in cmds[n_lib:]:
        subprocess.run(c, check=False)
    return [p for p in (out / "bin").iterdir() if os.access(p, os.X_OK)]


def fuzz_command(binary: Path, corpus: Path, artifacts: Path, seconds: int, focus: str | None,
                 dictionary: Path | None = None) -> list[str]:
    cmd = [str(binary), str(corpus), f"-max_total_time={seconds}", f"-artifact_prefix={artifacts}/",
           "-print_final_stats=1", "-timeout=10", "-rss_limit_mb=2048"]
    if focus:
        cmd.append(f"-focus_function={focus}")
    if dictionary and dictionary.exists():
        cmd.append(f"-dict={dictionary}")
    return cmd


def focus_was_set(log: str) -> bool:
    """libFuzzer prints 'INFO: Focus function is set to ...' only when the name resolved."""
    return "Focus function is set to" in log


def run_campaign(binaries: list[Path], targets: list[str], seconds: int, out: Path,
                 dictionary: Path | None = None) -> list[dict]:
    """Every harness x target for `seconds`; returns one record per run."""
    records = []
    for b in binaries:
        for t in targets:
            run_dir = out / "runs" / f"{b.name}__{t.replace(':', '_')}"
            corpus, arts = run_dir / "corpus", run_dir / "crashes"
            corpus.mkdir(parents=True, exist_ok=True)
            arts.mkdir(parents=True, exist_ok=True)
            cmd = fuzz_command(b, corpus, arts, seconds, t, dictionary)
            t0 = time.time()
            p = subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=seconds + 120)
            log = p.stdout + p.stderr
            (run_dir / "log.txt").write_text(log)
            crash = parse_report(log)
            records.append({"harness": b.name, "target": t, "seconds": round(time.time() - t0, 1),
                            "focus_found": focus_was_set(log),
                            "crash": crash, "cmd": shlex.join(cmd), "artifacts": sorted(x.name for x in arts.iterdir())})
    return records


def summarize(records: list[dict]) -> dict[str, list[str]]:
    pairs = [(f"{r['harness']}:{r['target']}", r["crash"]) for r in records if isinstance(r["crash"], Crash)]
    return dedupe(pairs)
