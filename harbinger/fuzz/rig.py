"""Forecast-guided fuzzing rig: build a project's libFuzzer harnesses with
sanitizers from a small recipe, then spend a time budget on the forecast's
targets with libFuzzer's -focus_function, and triage what crashes.

Nothing here reports anything anywhere: crashes stay in the output directory
for a human to review.
"""
from __future__ import annotations

import fnmatch
import glob
import hashlib
import os
import re
import shlex
import shutil
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from .triage import Crash, dedupe, parse_report

# UBSan checks as OSS-Fuzz enables them (no pointer-overflow, unsigned overflow or float division,
# which is defined IEEE behaviour), so findings
# are comparable to what the project's own fuzzing would flag.
UBSAN_CHECKS = ("array-bounds,bool,builtin,enum,integer-divide-by-zero,null,object-size,"
                "return,returns-nonnull-attribute,shift,signed-integer-overflow,unreachable,vla-bound")
SAN_FLAGS = ["-O1", "-g", "-fno-omit-frame-pointer", f"-fsanitize=address,{UBSAN_CHECKS}",
             f"-fno-sanitize-recover={UBSAN_CHECKS}"]
# libFuzzer options every arm gets (set once per run, e.g. by scripts/fuzz_rediscovery.py):
# value_profile adds comparison-operand distances as coverage, so the fuzzer climbs towards magic
# numbers and checksums one byte at a time instead of guessing them whole
ENGINE = {"value_profile": False}
RUN_ENV = {"UBSAN_OPTIONS": "print_stacktrace=1:halt_on_error=1:silence_unsigned_overflow=1",
           "ASAN_OPTIONS": "detect_leaks=1:allocator_may_return_null=1"}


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
    seeds: list[str] = field(default_factory=list)  # globs under the source tree
    local_seeds: list[str] = field(default_factory=list)  # globs relative to this repo (hand-written seeds)
    seed_max_bytes: int = 0  # skip larger seed files (0 = no cap); big captures slow every engine's start-up
    harness_dir: str | None = None  # harnesses kept in the project's own tree (relative to it), not in oss-fuzz
    cflags: list[str] = field(default_factory=list)  # extra compile flags, e.g. -std=c++11
    harness_includes: list[str] = field(default_factory=list)  # extra include dirs for harnesses only
    exclude_sources: list[str] = field(default_factory=list)  # globs (relative) dropped from library_sources
    harness_sources: dict[str, list[str]] = field(default_factory=dict)  # harness -> extra files (relative) linked into it only
    apt_packages: list[str] = field(default_factory=list)  # system packages the build needs (installed by CI)
    runtime_files: list[dict] = field(default_factory=list)  # [{from: glob, to: subdir, exclude: name glob}] data a harness reads next to its binary
    prepare: list[str] = field(default_factory=list)  # shell steps run once in the source tree first (e.g. ./autogen.sh)

    def harnesses_in(self, src: Path, oss_fuzz_dir: Path) -> Path:
        """Directory holding the harness sources for this checkout."""
        return src / self.harness_dir if self.harness_dir else oss_fuzz_dir / self.oss_fuzz_project

    @classmethod
    def load(cls, path: Path) -> "Recipe":
        return cls(**yaml.safe_load(Path(path).read_text()))


_INCLUDE_C = re.compile(r'^\s*#\s*include\s+"([^"]+\.c)"', re.M)


def included_sources(sources: list[str], include_dirs: list[Path]) -> set[Path]:
    """The .c files that another source pulls in with #include "x.c". Some versions of a project
    compile a third-party file that way and later versions compile it on its own, so one source
    glob fits every version only if these are left out of the separate compile."""
    out: set[Path] = set()
    for c in sources:
        try:
            text = Path(c).read_text(errors="replace")
        except OSError:
            continue
        for inc in _INCLUDE_C.findall(text):
            for base in (Path(c).parent, *include_dirs):
                if (base / inc).exists():
                    out.add((base / inc).resolve())
                    break
    return out


def compile_commands(r: Recipe, src: Path, harness_dir: Path, build: Path, cc: str = "clang",
                     cxx: str = "clang++") -> list[list[str]]:
    """clang commands: every library source to an object, then one link per harness."""
    inc = [f"-I{src / d}" for d in r.include_dirs] + [f"-D{d}" for d in r.defines] + list(r.cflags)
    hinc = [f"-I{src / d}" for d in r.harness_includes]
    cmds, objs = [], []
    sources = [c for pattern in r.library_sources for c in sorted(glob.glob(str(src / pattern)))]
    inlined = included_sources(sources, [src / d for d in r.include_dirs])
    for c in sources:
        rel = str(Path(c).relative_to(src))
        if any(fnmatch.fnmatch(rel, x) for x in r.exclude_sources):
            continue  # e.g. unit-test files with their own main()
        if Path(c).resolve() in inlined:
            continue  # compiled as part of the file that #includes it (a second copy would clash)
        o = build / "obj" / (rel.replace("/", "__") + ".o")  # full path: same-named files in two dirs
        comp = cxx if c.endswith((".cc", ".cpp", ".cxx")) else cc
        cmds.append([comp, *SAN_FLAGS, "-fsanitize=fuzzer-no-link", *inc, "-c", c, "-o", str(o)])
        objs.append(str(o))
    for h in r.harnesses:
        hs = next(iter(sorted(glob.glob(str(harness_dir / f"{h}.c*")))), str(harness_dir / f"{h}.c"))
        comp = cxx if hs.endswith((".cc", ".cpp", ".cxx")) else cc
        if any(o.endswith((".cc.o", ".cpp.o")) for o in objs) or comp == cxx:
            comp = cxx  # link C++ libraries with the C++ driver
        extra = [str(src / x) for x in r.harness_sources.get(h, []) if (src / x).exists()]
        cmds.append([comp, *SAN_FLAGS, "-fsanitize=fuzzer", *inc, *hinc, hs, *extra, *objs, *r.link_flags,
                     "-o", str(build / "bin" / h)])
    return cmds


PREPARED = ".harbinger-prepared"


def prepare_source(r: Recipe, src: Path) -> bool:
    """Run the recipe's preparation steps (generated headers such as config.h) once per checkout.
    A stamp file records success, so the AFL++ and libFuzzer builds of one tree share the work.
    Returns False when a step failed; the build then goes ahead and its own errors say why."""
    stamp = src / PREPARED
    if not r.prepare or stamp.exists():
        return True
    for step in r.prepare:
        if subprocess.run(step, shell=True, cwd=src, stdout=subprocess.DEVNULL).returncode != 0:
            return False
    stamp.write_text("\n".join(r.prepare) + "\n")
    return True


def install_runtime_files(r: Recipe, src: Path, bin_dir: Path) -> int:
    """Copy the data files harnesses load from their own directory (as OSS-Fuzz's build script puts
    them in $OUT), e.g. nDPI's protocol lists, which later harness versions assert they can read."""
    n = 0
    for spec in r.runtime_files:
        dest = bin_dir / spec.get("to", ".")
        for f in sorted(glob.glob(str(src / spec["from"]))):
            if os.path.isfile(f) and not fnmatch.fnmatch(Path(f).name, spec.get("exclude", "")):
                dest.mkdir(parents=True, exist_ok=True)
                shutil.copy(f, dest / Path(f).name)
                n += 1
    return n


def build(r: Recipe, src: Path, harness_dir: Path, out: Path, jobs: int = 4) -> list[Path]:
    prepare_source(r, src)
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
    install_runtime_files(r, src, out / "bin")
    return [p for p in (out / "bin").iterdir() if p.is_file() and os.access(p, os.X_OK)]


_SYMS: dict[str, dict[str, list[str]]] = {}
_CHOICE: dict[tuple[str, str], str] = {}
MAX_OVERLOADS = 8


def base_name(demangled: str) -> str:
    """Unqualified name of a demangled C++ symbol: 'ns::T<a::b>::f<int>(x) const' -> 'f'.
    Plain C names come back unchanged."""
    depth, cut = 0, len(demangled)
    for i, ch in enumerate(demangled):  # drop the parameter list (first '(' outside template args)
        if ch == "<":
            depth += 1
        elif ch == ">":
            depth -= 1
        elif ch == "(" and depth == 0 and not demangled.startswith("operator()", max(0, i - 8)):
            cut = i
            break
    head, parts, depth, cur = demangled[:cut], [], 0, ""
    i = 0
    while i < len(head):  # split on '::' outside template args, dropping the args themselves
        ch = head[i]
        if ch == "<":
            depth += 1
        elif ch == ">":
            depth -= 1
        elif depth == 0 and head.startswith("::", i):
            parts.append(cur)
            cur, i = "", i + 2
            continue
        elif depth == 0:
            cur += ch
        i += 1
    parts.append(cur)
    return parts[-1].strip()


def symbol_index(binary: Path) -> dict[str, list[str]]:
    """Unqualified name -> full demangled names of the functions defined in a binary.
    libFuzzer's -focus_function needs the full demangled name for C++ (with parameters);
    for C the bare name is already the full name."""
    key = str(Path(binary).resolve())
    if key not in _SYMS:
        out = subprocess.run(["nm", "-C", "--defined-only", key], capture_output=True, text=True,
                             errors="replace").stdout
        idx: dict[str, list[str]] = {}
        for line in out.splitlines():
            parts = line.split(" ", 2)
            if len(parts) == 3 and parts[1] in "TtWw":
                idx.setdefault(base_name(parts[2]), []).append(parts[2])
        _SYMS[key] = idx
    return _SYMS[key]


def focus_candidates(binary: Path, name: str) -> list[str]:
    """Full names libFuzzer accepts for `name` (a bare or qualified function name)."""
    if "(" in name:
        return [name]
    cands = symbol_index(binary).get(base_name(name), [])
    if "::" in name:  # qualified: keep the overloads in that scope
        scoped = [c for c in cands if c.split("(")[0].replace(" ", "").endswith(name.replace(" ", ""))]
        cands = scoped or cands
    return (cands or [name])[:MAX_OVERLOADS]


def resolve_focus(binary: Path, name: str) -> str:
    """The full name chosen for `name` in this binary (by focus_probe when it ran), else the first candidate."""
    return _CHOICE.get((str(Path(binary).resolve()), name)) or focus_candidates(binary, name)[0]


def fuzz_command(binary: Path, corpus: Path, artifacts: Path, seconds: int, focus: str | None,
                 dictionary: Path | None = None, keep_going: bool = False,
                 read_dirs: tuple[Path, ...] = ()) -> list[str]:
    """keep_going: fork mode that records each crash and carries on, so a shallow bug that
    fires in seconds does not end the run before a deeper one is reached."""
    # extra corpus directories are read at start-up only (new inputs go to the first): how a
    # libFuzzer slice picks up what a partner engine found
    cmd = [str(binary), str(corpus), *(str(d) for d in read_dirs if d.exists()), f"-max_total_time={seconds}", f"-artifact_prefix={artifacts}/",
           "-print_final_stats=1", "-timeout=10", "-rss_limit_mb=2048"]
    if keep_going:
        cmd += ["-fork=1", "-ignore_crashes=1", "-ignore_timeouts=1", "-ignore_ooms=1"]
    if focus:
        name = resolve_focus(binary, focus)
        if keep_going and re.search(r"[^\w:.~]", name):
            # fork mode re-launches workers through /bin/sh with flags unquoted, so a C++ signature
            # ("f(int) const") was a shell syntax error and every worker died: quote it for sh
            name = "'" + name.replace("'", "'\\''") + "'"
        cmd.append(f"-focus_function={name}")
    if dictionary and dictionary.exists():
        cmd.append(f"-dict={dictionary}")
    if ENGINE["value_profile"]:
        cmd.append("-use_value_profile=1")
    return cmd


def focus_was_set(log: str) -> bool:
    """libFuzzer prints 'INFO: Focus function is set to ...' only when the name resolved."""
    return "Focus function is set to" in log


def _env() -> dict[str, str]:
    return {**os.environ, **RUN_ENV}


def _probe_env() -> dict[str, str]:
    """Reach probes count which inputs run a function; a leak report would end the pass early
    (AFL++ runs without leak checking, so its queue can hold inputs that leak)."""
    env = _env()
    env["ASAN_OPTIONS"] = env["ASAN_OPTIONS"].replace("detect_leaks=1", "detect_leaks=0")
    return env


def collect_seeds(r: Recipe, src: Path, dest: Path) -> Path:
    dest.mkdir(parents=True, exist_ok=True)
    patterns = [str(src / p) for p in r.seeds] + list(r.local_seeds)
    for pattern in patterns:
        for f in sorted(glob.glob(pattern)):
            if r.seed_max_bytes and os.path.getsize(f) > r.seed_max_bytes:
                continue
            shutil.copy(f, dest / Path(f).name)
    return dest


_TOUCH = re.compile(r"INFO: (\d+)/(\d+) inputs touch the focus function")


_BAD_SEEDS: dict[str, set[str]] = {}
_UNIT = re.compile(r"Test unit written to \S*crash-([0-9a-f]{40})")


def _probe_dir(seeds: Path, scratch: Path) -> Path:
    """`seeds`, minus inputs known to crash this build (as symlinks in a scratch dir)."""
    bad = _BAD_SEEDS.get(str(seeds.resolve()))
    if not bad:
        return seeds
    d = scratch / ("seeds_ok_" + hashlib.sha1(",".join(sorted(bad)).encode()).hexdigest()[:10])
    if not d.exists():
        d.mkdir(parents=True)
        for f in seeds.iterdir():
            if hashlib.sha1(f.read_bytes()).hexdigest() not in bad:
                (d / f.name).symlink_to(f.resolve())
    return d


def focus_probe(binary: Path, seeds: Path, focus: str, timeout: int = 120, scratch: Path | None = None,
                retries: int = 12) -> int:
    """How many seed inputs execute `focus` in this harness (-1 if the name did not resolve).
    C++ names are matched to the binary's full demangled symbols; with several overloads the
    one most seeds execute is kept for later runs. A seed that crashes the (old, buggy) build
    would end the pass before the count, so it is set aside and the pass retried. Runs in a
    scratch directory: harnesses write temp files to the cwd, and a crashing seed leaves its
    artifact there rather than in the repository."""
    scratch = (scratch or Path(".cache/fuzzwork/probe")).resolve()
    scratch.mkdir(parents=True, exist_ok=True)
    key = str(seeds.resolve())
    best, best_name = -1, None
    for cand in focus_candidates(binary, focus):
        for _ in range(retries):
            try:
                p = subprocess.run([str(binary.resolve()), str(_probe_dir(seeds, scratch).resolve()), "-runs=0",
                                    f"-focus_function={cand}", f"-artifact_prefix={scratch}/"],
                                   cwd=scratch, capture_output=True, text=True, errors="replace", timeout=timeout,
                                   env=_probe_env())
            except subprocess.TimeoutExpired:
                # the seed pass itself outran the limit (a harness that is slow on foreign seeds, e.g.
                # packet captures fed to a config parser): no count, so treat as not reached
                best, best_name = max(best, 0), best_name or cand
                break
            log = p.stdout + p.stderr
            if not focus_was_set(log):
                break
            m = _TOUCH.search(log)
            if m:
                n = int(m.group(1))
                if n > best:
                    best, best_name = n, cand
                break
            u = _UNIT.search(log)
            if not u or u.group(1) in _BAD_SEEDS.get(key, set()):
                best, best_name = max(best, 0), best_name or cand
                break
            _BAD_SEEDS.setdefault(key, set()).add(u.group(1))
    if best_name is not None:
        _CHOICE[(str(Path(binary).resolve()), focus)] = best_name
    return best


def pair_targets(binaries: list[Path], seeds: Path, targets: list[str], per_target: int = 2) -> list[tuple[Path, str, int]]:
    """For each target, the harnesses whose seeds reach it most (ties broken by name)."""
    pairs = []
    for t in targets:
        hits = sorted(((focus_probe(b, seeds, t), b) for b in binaries), key=lambda x: (-x[0], x[1].name))
        pairs += [(b, t, n) for n, b in hits[:per_target] if n > 0]
    return pairs


def replay_artifacts(binary: Path, arts: Path, t0: float, limit: int = 60) -> list[tuple[float, Crash]]:
    """Re-run each saved crash input to get its report; (seconds after start, crash), oldest first."""
    out = []
    files = sorted((f for f in arts.iterdir() if f.name.startswith("crash-")), key=lambda f: f.stat().st_mtime)
    for f in files[:limit]:
        try:
            p = subprocess.run([str(binary.resolve()), str(f.resolve())], capture_output=True, text=True,
                               errors="replace", timeout=60, env=_env(), cwd=arts)
        except subprocess.TimeoutExpired:
            continue
        c = parse_report(p.stdout + p.stderr)
        if c is not None:
            out.append((round(f.stat().st_mtime - t0, 1), c))
    return out


def run_one(binary: Path, focus: str | None, seconds: int, run_dir: Path, seeds: Path | None,
            dictionary: Path | None, keep_going: bool = False, read_dirs: tuple[Path, ...] = ()) -> dict:
    corpus, arts = run_dir / "corpus", run_dir / "crashes"
    if seeds and seeds.exists() and not corpus.exists():
        shutil.copytree(seeds, corpus)
    corpus.mkdir(parents=True, exist_ok=True)
    arts.mkdir(parents=True, exist_ok=True)
    cmd = fuzz_command(binary.resolve(), corpus.resolve(), arts.resolve(), seconds, focus,
                       dictionary.resolve() if dictionary else None, keep_going,
                       tuple(d.resolve() for d in read_dirs))
    t0 = time.time()
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=seconds + 300,
                           env=_env(), cwd=run_dir)
        log = p.stdout + p.stderr
    except subprocess.TimeoutExpired as e:
        log = (e.stdout or b"").decode(errors="replace") + (e.stderr or b"").decode(errors="replace")
    (run_dir / "log.txt").write_text(log)
    crashes = replay_artifacts(binary, arts, t0) if keep_going else []
    return {"crashes": crashes, "harness": binary.name, "target": focus or "", "seconds": round(time.time() - t0, 1),
            "focus_found": focus_was_set(log) if focus else None, "crash": parse_report(log),
            "cov": final_stat(log, "cov"), "execs": final_stat(log, "stat::number_of_executed_units"),
            "cmd": shlex.join(cmd), "artifacts": sorted(x.name for x in arts.iterdir())}


def final_stat(log: str, key: str) -> int | None:
    """Last 'cov: N' from status lines, or a -print_final_stats value."""
    if key.startswith("stat::"):
        m = re.findall(rf"^{re.escape(key)}:\s*(\d+)", log, re.M)
    else:
        m = re.findall(rf"\b{key}: (\d+)", log)
    return int(m[-1]) if m else None


def run_pairs(pairs: list[tuple[Path, str | None]], seconds: int, out: Path, seeds: Path | None = None,
              dictionary: Path | None = None, jobs: int = 4) -> list[dict]:
    """Run each (harness, focus) pair for `seconds`, `jobs` at a time."""
    def go(i_pair):
        i, (b, t) = i_pair
        run_dir = out / "runs" / f"{i:03d}_{b.name}__{(t or 'unfocused').replace(':', '_')}"
        return run_one(b, t, seconds, run_dir, seeds, dictionary)
    with ThreadPoolExecutor(jobs) as ex:
        return list(ex.map(go, enumerate(pairs)))


def summarize(records: list[dict]) -> dict[str, list[str]]:
    pairs = [(f"{r['harness']}:{r['target']}", r["crash"]) for r in records if isinstance(r["crash"], Crash)]
    return dedupe(pairs)


# --- AFL++ as a second engine -------------------------------------------------------------------
# The same libFuzzer-style harnesses, compiled with afl-clang-fast (AFL++'s driver replaces
# -fsanitize=fuzzer), plus a CmpLog build that records comparison operands so AFL++ can solve
# magic values and checksums ("input-to-state" mutation). Crashes are replayed on the libFuzzer
# build, so both engines' crashes are parsed and matched the same way.

# Memory: AFL++ runs targets with -m none, and its libFuzzer driver keeps one persistent process
# for INT_MAX inputs, so each target (and each CmpLog server) used to grow for the whole campaign:
# ASan's 256 MB default quarantine fills within seconds, leaks are never checked (detect_leaks=0)
# and nothing bounded a single huge allocation. With two of these per campaign and several paused
# campaigns per trial times several trials per runner, a 7 GB CI runner ran out (exit 137). Now the
# quarantine is 64 MB and an allocation over 2 GB returns NULL, as libFuzzer's -rss_limit_mb=2048
# (with its matching malloc limit) bounds the libFuzzer runs; pool trials also share a cap on live
# campaigns per runner (--pool-campaigns).
#
# No AFL_FUZZER_LOOPCOUNT: the persistent process must not be re-forked. AFL++ 4.09c reads
# "-t 10000+" as "time out after the slowest seed's exec_us, taken as milliseconds", so a fast
# harness runs with a timeout of 11-88 ms (nDPI fuzz_process_packet). The driver forks before the
# harness's lazy one-time set-up (nDPI's detection module: about as long as that timeout), so with
# a loop count every re-forked child timed out in its set-up, was killed, and the next one did the
# same: from the first re-fork on, every execution was a timeout (about 60 a second instead of
# 8000; fuzz_process_packet found 36-290 queue entries per 225 s slice instead of ~1700). Even
# without that, re-forking every 10000 inputs halved fuzz_ndpi_reader's executions per second
# (1400-1900 vs 3300-4000), whose harness keeps global state. OSV-2022-376 and the other
# fuzz_ndpi_reader re-finds went from 3-4/4 to 0/4 per pool arm with it: the bug is in a dissector
# fuzz_process_packet reaches too, and locally that harness made the re-finds once it ran again.
AFL_ENV = {"AFL_SKIP_CPUFREQ": "1", "AFL_I_DONT_CARE_ABOUT_MISSING_CRASHES": "1", "AFL_NO_UI": "1",
           "AFL_QUIET": "1", "AFL_NO_AFFINITY": "1", "AFL_SYNC_TIME": "1",  # sync every minute (default 30)
           "ASAN_OPTIONS": "abort_on_error=1:symbolize=0:detect_leaks=0:allocator_may_return_null=1:"
                           "quarantine_size_mb=64:malloc_limit_mb=2048",
           "UBSAN_OPTIONS": "halt_on_error=1:abort_on_error=1:silence_unsigned_overflow=1"}


def build_afl(r: Recipe, src: Path, harness_dir: Path, out: Path, jobs: int = 4) -> dict[str, tuple[Path, Path]]:
    """{harness: (afl binary, cmplog binary)} for the harnesses that built with both."""
    prepare_source(r, src)
    bins: dict[str, dict[str, Path]] = {}
    for variant, extra in (("afl", {}), ("cmplog", {"AFL_LLVM_CMPLOG": "1"})):
        b = out / variant
        (b / "obj").mkdir(parents=True, exist_ok=True)
        (b / "bin").mkdir(parents=True, exist_ok=True)
        cmds = compile_commands(r, src, harness_dir, b, cc="afl-clang-fast", cxx="afl-clang-fast++")
        env = {**os.environ, "AFL_QUIET": "1", **extra}
        n_lib = len(cmds) - len(r.harnesses)
        running: list[subprocess.Popen] = []
        for c in cmds[:n_lib]:
            running.append(subprocess.Popen(c, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
            if len(running) >= jobs:
                running.pop(0).wait()
        for p in running:
            p.wait()
        for c in cmds[n_lib:]:
            subprocess.run(c, env=env, check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        install_runtime_files(r, src, b / "bin")
        for p in (b / "bin").iterdir():
            if p.is_file() and os.access(p, os.X_OK):
                bins.setdefault(p.name, {})[variant] = p
    return {h: (v["afl"], v["cmplog"]) for h, v in bins.items() if len(v) == 2}


def afl_command(afl_bin: Path, cmplog_bin: Path | None, seeds: Path, out: Path, seconds: int,
                dictionary: Path | None = None) -> list[str]:
    cmd = ["afl-fuzz", "-V", str(seconds), "-i", str(seeds), "-o", str(out), "-m", "none", "-t", "10000+"]
    if cmplog_bin is not None:
        cmd += ["-c", str(cmplog_bin), "-l", "2AT"]  # CmpLog with transforming solver
    if dictionary and dictionary.exists():
        cmd += ["-x", str(dictionary)]
    return cmd + ["--", str(afl_bin)]


def afl_run_time(inst: Path) -> int:
    """Seconds of fuzzing an AFL++ instance has done so far (fuzzer_stats run_time), 0 if unknown."""
    st = inst / "fuzzer_stats"
    if not st.exists():
        return 0
    m = re.search(r"^run_time\s*:\s*(\d+)", st.read_text(), re.M)
    return int(m.group(1)) if m else 0


def afl_stat(inst: Path, key: str) -> int | None:
    """An integer field of an AFL++ instance's fuzzer_stats, None if missing."""
    st = inst / "fuzzer_stats"
    if not st.exists():
        return None
    m = re.search(rf"^{key}\s*:\s*(\d+)", st.read_text(), re.M)
    return int(m.group(1)) if m else None


def afl_found(inst: Path) -> int:
    """Queue entries an AFL++ session found by fuzzing so far (its seeds, named orig:, excluded).
    Read from the queue directory, which AFL++ writes the moment it keeps an input; corpus_found
    in fuzzer_stats is rewritten only once a minute, so a slice under a minute read 0 and a longer
    one read a count up to a minute old (every 32 s warm-up slice on Little-CMS read 0, and a
    restarted campaign's first slice usually did)."""
    q = inst / "queue"
    if not q.exists():
        return 0
    return sum(1 for f in q.iterdir() if f.name.startswith("id:") and ",orig:" not in f.name)


def proc_state(pid: int) -> str | None:
    """One-letter state of a process (R running, S sleeping, T stopped, ...), None if gone."""
    try:
        return Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0]
    except (OSError, IndexError):
        return None


def afl_crash_time(name: str) -> float | None:
    """Seconds into the run, from AFL++'s crash file name (…,time:15134,… is in milliseconds)."""
    m = re.search(r"time:(\d+)", name)
    return round(int(m.group(1)) / 1000, 1) if m else None


def run_afl(afl_bin: Path, cmplog_bin: Path | None, replay_bin: Path, seconds: int, run_dir: Path,
            seeds: Path, dictionary: Path | None = None, limit: int = 60, seen: set | None = None) -> dict:
    """One AFL++ trial, or one more slice of it: when run_dir already holds an earlier session,
    a new session starts from that session's queue (in its own output directory: resuming in place
    with -i - was refused as "directory in use" while the old session's processes wound down, so
    every later slice exited at once). Crash files named in `seen` are skipped and new ones added
    to it. The latest queue is copied to run_dir/corpus at the end (for closeness)."""
    run_dir.mkdir(parents=True, exist_ok=True)
    prev = sorted((d for d in run_dir.glob("afl*") if (d / "default" / "queue").exists()),
                  key=lambda d: int(d.name[3:] or 0))
    out = run_dir / ("afl" if not prev else f"afl{len(prev)}")
    start = seeds
    if prev:  # previous queue (files only) as this session's seeds
        start = run_dir / f"seeds{len(prev)}"
        start.mkdir(exist_ok=True)
        for f in (prev[-1] / "default" / "queue").iterdir():
            if f.is_file():
                shutil.copy(f, start / f"q{len(os.listdir(start))}")
    cmd = afl_command(afl_bin.resolve(), cmplog_bin.resolve() if cmplog_bin else None, start.resolve(),
                      out.resolve(), seconds, dictionary.resolve() if dictionary else None)
    t0 = time.time()
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=seconds + 600,
                           env={**os.environ, **AFL_ENV}, cwd=run_dir)
        log = p.stdout[-20000:] + p.stderr[-20000:]
    except subprocess.TimeoutExpired:
        log = "timeout"
    (run_dir / "log.txt").write_text(log)
    inst = out / "default"
    crashes = []
    seen = seen if seen is not None else set()
    cdir = inst / "crashes"
    files = sorted((f for f in cdir.iterdir() if f.name.startswith("id:") and f"{out.name}/{f.name}" not in seen),
                   key=lambda f: afl_crash_time(f.name) or 0) if cdir.exists() else []
    seen.update(f"{out.name}/{f.name}" for f in files)
    for f in files[:limit]:
        try:
            q = subprocess.run([str(replay_bin.resolve()), str(f.resolve())], capture_output=True, text=True,
                               errors="replace", timeout=60, env=_env(), cwd=run_dir)
        except subprocess.TimeoutExpired:
            continue
        c = parse_report(q.stdout + q.stderr)
        if c is not None:
            crashes.append((afl_crash_time(f.name) or 0.0, c))
    corpus = run_dir / "corpus"
    if (inst / "queue").exists():
        shutil.rmtree(corpus, ignore_errors=True)
        corpus.mkdir()
        for f in (inst / "queue").iterdir():
            if f.is_file():
                shutil.copy(f, corpus / f"q{len(os.listdir(corpus))}")
    stats = {}
    if (inst / "fuzzer_stats").exists():
        for line in (inst / "fuzzer_stats").read_text().splitlines():
            k, _, v = line.partition(":")
            stats[k.strip()] = v.strip()
    return {"crashes": crashes, "harness": replay_bin.name, "target": "", "seconds": round(time.time() - t0, 1),
            "cov": int(stats["edges_found"]) if stats.get("edges_found", "").isdigit() else None,
            "execs": int(stats["execs_done"]) if stats.get("execs_done", "").isdigit() else None,
            "cmd": shlex.join(cmd)}


def descendants(pid: int) -> list[int]:
    """Every live descendant of a process (from /proc), whatever session or group it moved to."""
    children: dict[int, list[int]] = {}
    for d in Path("/proc").iterdir():
        if not d.name.isdigit():
            continue
        try:
            stat = (d / "stat").read_text()
        except OSError:
            continue
        ppid = int(stat.rsplit(")", 1)[1].split()[1])  # the command name may hold spaces or ')'
        children.setdefault(ppid, []).append(int(d.name))
    out, todo = [], [pid]
    while todo:
        for c in children.get(todo.pop(), []):
            out.append(c)
            todo.append(c)
    return out


class AflPool:
    """One AFL++ campaign per harness, all kept alive and time-sliced: a slice resumes one campaign
    (SIGCONT) and pauses it again (SIGSTOP) when the slice ends. afl-fuzz runs in a process group of
    its own, but it moves its fork servers (target and CmpLog) into sessions of their own, so a
    pause also stops any target process still running an input: with afl-fuzz stopped nothing
    enforces the timeout, and a slow or runaway input kept running (and allocating) for as long as
    the campaign stayed paused. Switching harness costs nothing and every campaign keeps its own
    queue, calibration and scheduling state. Seconds are wall-clock seconds of the slice."""

    def __init__(self, bins: dict[str, tuple[Path, Path | None, Path]], run_dir: Path, seeds: Path,
                 dictionary: Path | None = None, limit: int = 60, max_alive: int = 3):
        """bins: harness -> (afl binary, cmplog binary, replay binary). A paused sanitizer build still
        holds its memory (0.4-0.6 GB per campaign on Little-CMS), so at most `max_alive` campaigns are
        kept; the least recently run one beyond that is stopped and, if chosen again, restarted
        from its own queue in a new session directory (afl1, afl2, ...)."""
        self.bins, self.run_dir, self.seeds, self.dict, self.limit = bins, run_dir, seeds, dictionary, limit
        self.max_alive = max_alive
        self.procs: dict[str, subprocess.Popen] = {}
        self.session: dict[str, int] = {h: 0 for h in bins}
        self.order: list[str] = []  # alive campaigns, least recently run first
        self.restarts = 0
        self.seen: dict[str, set[str]] = {h: set() for h in bins}
        self.last_found: dict[str, int] = {h: 0 for h in bins}
        self.ready: dict[str, bool] = {h: False for h in bins}  # session past its dry run (fuzzer_stats written)
        self.held: dict[str, list[int]] = {h: [] for h in bins}  # target processes this pool stopped
        self.kids: dict[str, list[tuple[int, str]]] = {h: [] for h in bins}  # last seen descendants (pid, start time)
        self.elapsed = 0.0  # fuzzing seconds over all slices so far (the campaign clock)
        self.crashes: list[tuple[float, Crash]] = []
        self.kinds: set[tuple] = set()  # crash signatures seen in any harness

    def _out(self, h: str, session: int | None = None) -> Path:
        s = self.session[h] if session is None else session
        return self.run_dir / h / ("afl" if s == 0 else f"afl{s}")

    def _inst(self, h: str) -> Path:
        return self._out(h) / "default"

    def _start(self, h: str) -> subprocess.Popen:
        ab, cb, _ = self.bins[h]
        d = self.run_dir / h
        d.mkdir(parents=True, exist_ok=True)
        start = self.seeds
        if self._inst(h).exists():  # restart after eviction: new session from this campaign's queue
            q = self._inst(h) / "queue"
            self.session[h] += 1
            self.restarts += 1
            start = d / f"seeds{self.session[h]}"
            start.mkdir(exist_ok=True)
            for i, f in enumerate(sorted(x for x in q.iterdir() if x.is_file()) if q.exists() else []):
                shutil.copy(f, start / f"q{i}")
            self.last_found[h] = 0  # a new session counts from zero; its seeds are old finds
        self.ready[h], self.held[h] = False, []
        # -V far beyond any budget: the pool, not AFL++, decides when a campaign stops
        cmd = afl_command(ab.resolve(), cb.resolve() if cb else None, start.resolve(), self._out(h).resolve(),
                          10 ** 7, self.dict.resolve() if self.dict else None)
        log = (d / f"log{self.session[h]}.txt").open("w")
        return subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, env={**os.environ, **AFL_ENV},
                                cwd=d, start_new_session=True)

    def _stop(self, h: str) -> None:
        """Kill a campaign with everything it started. AFL++ moves its fork servers (target and
        CmpLog) into sessions of their own, so killing afl-fuzz's process group left them running,
        each holding a sanitizer build's memory: every eviction leaked about 1 GB until CI runners
        were shut down."""
        import signal
        p = self.procs.pop(h, None)
        if h in self.order:
            self.order.remove(h)
        if p is None:
            return
        if p.poll() is not None:  # afl-fuzz already gone: its fork servers were re-parented, kill them by record
            self._kill_recorded(h)
            return
        kids = descendants(p.pid)
        for pid in self.held[h]:
            self._kill(pid, signal.SIGCONT)
        self.held[h] = []
        # resume, then ask afl-fuzz to stop: on SIGINT it removes its shared-memory coverage maps;
        # killed outright it leaves them behind (System V segments outlive the process), which
        # leaked ~25 MB per stopped campaign, ~5 GB in one 4-trial run, until CI runners died
        self._signal_proc(p, signal.SIGCONT)
        if p.poll() is None:
            p.send_signal(signal.SIGINT)
            try:
                p.wait(timeout=20)
            except subprocess.TimeoutExpired:
                self._signal_proc(p, signal.SIGKILL)
        for pid in kids:
            self._kill(pid, signal.SIGKILL)
        self._kill_recorded(h)
        try:
            p.wait(timeout=30)
        except subprocess.TimeoutExpired:
            pass

    @staticmethod
    def _kill(pid: int, sig: int) -> None:
        try:
            os.kill(pid, sig)
        except (ProcessLookupError, PermissionError):
            pass

    @staticmethod
    def _start_time(pid: int) -> str | None:
        try:
            return Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[19]
        except (OSError, IndexError):
            return None

    def _kill_recorded(self, h: str) -> None:
        """SIGKILL the descendants recorded at the last pause, if they are still the same processes
        (same start time: a pid can be reused)."""
        import signal
        for pid, started in self.kids.get(h, []):
            if self._start_time(pid) == started:
                self._kill(pid, signal.SIGKILL)
        self.kids[h], self.held[h] = [], []

    def _pause(self, h: str, grace: float = 0.3) -> None:
        """Stop afl-fuzz, give the input in flight `grace` seconds to finish, then stop any of its
        descendants still running (a target on a slow input). Processes already stopped or asleep are
        left alone: a persistent-mode target stops itself between inputs and is woken by its fork
        server, so waking it from here would run an input twice."""
        import signal
        p = self.procs.get(h)
        if p is None:
            return
        self._signal_proc(p, signal.SIGSTOP)
        kids = descendants(p.pid)
        self.kids[h] = [(k, st) for k in kids if (st := self._start_time(k)) is not None]
        end = time.time() + grace
        busy = [k for k in kids if proc_state(k) in ("R", "D")]
        while busy and time.time() < end:
            time.sleep(0.05)
            busy = [k for k in busy if proc_state(k) in ("R", "D")]
        for k in busy:
            self._kill(k, signal.SIGSTOP)
        self.held[h] = busy

    def _resume(self, h: str) -> None:
        import signal
        for pid in self.held[h]:
            self._kill(pid, signal.SIGCONT)
        self.held[h] = []
        self._signal(h, signal.SIGCONT)

    @staticmethod
    def _signal_proc(p: subprocess.Popen, sig: int) -> None:
        if p.poll() is None:
            try:
                os.killpg(p.pid, sig)
            except ProcessLookupError:
                pass

    def _signal(self, h: str, sig: int) -> None:
        p = self.procs.get(h)
        if p is not None:
            self._signal_proc(p, sig)

    def queue_size(self, h: str) -> int:
        q = self._inst(h) / "queue"
        return sum(1 for f in q.iterdir() if f.name.startswith("id:")) if q.exists() else 0

    def run(self, h: str, seconds: float) -> dict:
        """Fuzz harness h for `seconds`, then pause it. Returns seconds spent, fuzz_seconds (the part
        after a new session's dry run, when it re-runs its starting queue and finds nothing new), new
        queue entries (discoveries, counted live from the queue), and the new crashes, replayed on the
        libFuzzer build and dated on the campaign clock by their file time."""
        if h not in self.procs or self.procs[h].poll() is not None:
            if h in self.procs:  # died on its own: clean up what it left behind
                self._stop(h)
            while len(self.order) >= self.max_alive:
                self._stop(self.order[0])
            t0 = time.time()
            self.procs[h] = self._start(h)
        else:
            t0 = time.time()
            self._resume(h)
        if h in self.order:
            self.order.remove(h)
        self.order.append(h)
        end = t0 + seconds
        ready_at = t0 if self.ready[h] else None
        while time.time() < end and self.procs[h].poll() is None:
            if ready_at is None and (self._inst(h) / "fuzzer_stats").exists():
                ready_at, self.ready[h] = time.time(), True  # AFL++ writes its stats once the dry run is done
            time.sleep(min(1.0 if ready_at is not None else 0.25, max(end - time.time(), 0)))
        stop = time.time()
        if ready_at is None and (self._inst(h) / "fuzzer_stats").exists():
            ready_at, self.ready[h] = stop, True
        self._pause(h)
        took = stop - t0
        fuzz = max(stop - ready_at, 0.0) if ready_at is not None else 0.0
        q = self.queue_size(h)
        found = afl_found(self._inst(h))
        new = max(found - self.last_found[h], 0)
        self.last_found[h] = found
        crashes = self._new_crashes(h, t0)
        self.elapsed += took
        sigs = {(c.kind, tuple(c.frames[:3])) for _, c in crashes} - self.kinds
        self.kinds |= sigs
        # crashes = new distinct crash kinds (AFL++ saves many files for one bug)
        return {"seconds": round(took, 1), "fuzz_seconds": round(fuzz, 1), "new": new, "crashes": len(sigs),
                "queue": q}

    def _new_crashes(self, h: str, t0: float) -> list[tuple[float, Crash]]:
        cdir = self._inst(h) / "crashes"
        if not cdir.exists():
            return []
        tag = self._out(h).name
        files = sorted((f for f in cdir.iterdir() if f.name.startswith("id:") and f"{tag}/{f.name}" not in self.seen[h]),
                       key=lambda f: f.stat().st_mtime)
        self.seen[h].update(f"{tag}/{f.name}" for f in files)
        out = []
        for f in files[:self.limit]:
            try:
                q = subprocess.run([str(self.bins[h][2].resolve()), str(f.resolve())], capture_output=True,
                                   text=True, errors="replace", timeout=60, env=_env(), cwd=self.run_dir / h)
            except subprocess.TimeoutExpired:
                continue
            c = parse_report(q.stdout + q.stderr)
            if c is not None:
                when = self.elapsed + min(max(f.stat().st_mtime - t0, 0.0), time.time() - t0)
                out.append((round(when, 1), c))
        self.crashes += out
        return out

    def close(self) -> None:
        """Stop every campaign and copy each queue to <run_dir>/<harness>/corpus (for reach probes)."""
        for h in list(self.procs):
            self._stop(h)
        for h in self.bins:
            q, corpus = self._inst(h) / "queue", self.run_dir / h / "corpus"
            if q.exists():
                shutil.rmtree(corpus, ignore_errors=True)
                corpus.mkdir()
                for i, f in enumerate(sorted(x for x in q.iterdir() if x.is_file())):
                    shutil.copy(f, corpus / f"q{i}")

    def __enter__(self) -> "AflPool":
        return self

    def __exit__(self, *exc) -> None:
        self.close()


def _afl_crashes(inst: Path, replay_bin: Path, cwd: Path, limit: int = 60) -> list[tuple[float, Crash]]:
    cdir = inst / "crashes"
    files = sorted((f for f in cdir.iterdir() if f.name.startswith("id:")),
                   key=lambda f: afl_crash_time(f.name) or 0) if cdir.exists() else []
    out = []
    for f in files[:limit]:
        try:
            q = subprocess.run([str(replay_bin.resolve()), str(f.resolve())], capture_output=True, text=True,
                               errors="replace", timeout=60, env=_env(), cwd=cwd)
        except subprocess.TimeoutExpired:
            continue
        c = parse_report(q.stdout + q.stderr)
        if c is not None:
            out.append((afl_crash_time(f.name) or 0.0, c))
    return out


def run_ensemble(afl_bin: Path, cmplog_bin: Path | None, replay_bin: Path, seconds: int, run_dir: Path,
                 seeds: Path, dictionary: Path | None, partner: list[tuple[str | None, int]] | None,
                 secondaries: int = 1) -> dict:
    """Two fuzzers side by side for `seconds`, one shared pool of inputs. AFL++ main instance
    (CmpLog) plus either a second AFL++ instance (partner=None: the unaimed control) or a series
    of libFuzzer slices [(focus, seconds), ...] aimed at forecast functions. AFL++ imports the
    libFuzzer corpus as a foreign queue (-F), and each libFuzzer slice starts from AFL++'s queue,
    so whatever either engine finds, the other builds on. (libFuzzer's new inputs are published as
    a pseudo AFL++ instance, out/lf/queue/id:NNNNNN, which the main instance syncs like a peer;
    AFL++ 4.09's -F foreign queue was never imported in testing.)"""
    run_dir.mkdir(parents=True, exist_ok=True)
    out = (run_dir / "afl").resolve()
    lf_queue = out / "lf" / "queue"
    lf_queue.mkdir(parents=True, exist_ok=True)
    published: set[str] = set()
    main = afl_command(afl_bin.resolve(), cmplog_bin.resolve() if cmplog_bin else None, seeds.resolve(), out,
                       seconds, dictionary.resolve() if dictionary else None)
    main[1:1] = ["-M", "main"]
    env = {**os.environ, **AFL_ENV}
    t0 = time.time()
    procs = [subprocess.Popen(main, cwd=run_dir, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)]
    lf_crashes: list[tuple[float, Crash]] = []
    if partner is None:
        # secondaries vary the power schedule, as AFL++'s multi-core guide suggests
        for i, sched in zip(range(secondaries), ("explore", "coe", "rare", "fast", "seek", "lin")):
            sec = afl_command(afl_bin.resolve(), None, seeds.resolve(), out, seconds,
                              dictionary.resolve() if dictionary else None)
            sec[1:1] = ["-S", f"s{i + 1}", "-p", sched]
            procs.append(subprocess.Popen(sec, cwd=run_dir, env=env, stdout=subprocess.DEVNULL,
                                          stderr=subprocess.DEVNULL))
    else:
        offset = 0.0
        for focus, sl in partner:
            if time.time() - t0 + 5 > seconds:
                break
            sl = int(min(sl, seconds - (time.time() - t0)))
            rec = run_one(replay_bin, focus, sl, run_dir / "lfrun", seeds, dictionary, keep_going=True,
                          read_dirs=(out / "main" / "queue",))
            offset = time.time() - t0
            for when, c in rec["crashes"]:
                lf_crashes.append((round(offset - rec["seconds"] + when, 1), c))
            for f in (run_dir / "lfrun" / "crashes").iterdir():
                if f.name.startswith("crash-"):
                    f.rename(f.with_name("seen-" + f.name))
            for f in sorted((run_dir / "lfrun" / "corpus").iterdir()):  # hand new inputs to AFL++
                if f.is_file() and f.name not in published:
                    shutil.copy(f, lf_queue / f"id:{len(published):06d},src:lf")
                    published.add(f.name)
    for p in procs:
        try:
            p.wait(timeout=max(seconds - (time.time() - t0), 0) + 600)
        except subprocess.TimeoutExpired:
            p.kill()
    crashes = sorted(lf_crashes + [x for inst in out.iterdir() if inst.is_dir() and inst.name != "lf"
                                   for x in _afl_crashes(inst, replay_bin, run_dir)], key=lambda x: x[0])
    corpus = run_dir / "corpus"
    if not corpus.exists() and (out / "main" / "queue").exists():
        corpus.mkdir()
        for f in (out / "main" / "queue").iterdir():
            if f.is_file():
                shutil.copy(f, corpus / f"q{len(os.listdir(corpus))}")
    edges = None
    st = out / "main" / "fuzzer_stats"
    if st.exists():
        m = re.search(r"edges_found\s*:\s*(\d+)", st.read_text())
        edges = int(m.group(1)) if m else None
    return {"crashes": crashes, "harness": replay_bin.name, "seconds": round(time.time() - t0, 1), "cov": edges}
