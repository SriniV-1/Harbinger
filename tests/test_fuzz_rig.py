from pathlib import Path

from harbinger.fuzz.rig import Recipe, compile_commands, fuzz_command


def test_recipe_and_commands(tmp_path):
    src = tmp_path / "src"
    (src / "src").mkdir(parents=True)
    for n in ("a.c", "b.c"):
        (src / "src" / n).write_text("int x;")
    hd = tmp_path / "h"
    hd.mkdir()
    (hd / "fz.c").write_text("")
    r = Recipe(project="p", repo="r", oss_fuzz_project="p", library_sources=["src/*.c"], include_dirs=["include"],
               harnesses=["fz"], link_flags=["-lm"])
    cmds = compile_commands(r, src, hd, tmp_path / "build")
    assert len(cmds) == 3
    assert all("-fsanitize=fuzzer-no-link" in c for c in cmds[:2])
    link = cmds[-1]
    assert "-fsanitize=fuzzer" in link and link[-1].endswith("bin/fz") and "-lm" in link


def test_lcms_recipe_loads():
    r = Recipe.load(Path("configs/fuzz/lcms.yaml"))
    assert r.oss_fuzz_project == "lcms" and "cms_transform_fuzzer" in r.harnesses


def test_fuzz_command_focus():
    c = fuzz_command(Path("bin/fz"), Path("corp"), Path("arts"), 60, "cmsReadTag")
    assert "-focus_function=cmsReadTag" in c and "-max_total_time=60" in c


def test_focus_was_set():
    from harbinger.fuzz.rig import focus_was_set
    assert focus_was_set("INFO: Focus function is set to 'cmsReadTag'\n")
    assert not focus_was_set("ERROR: Failed to set focus function. Make sure the function name is valid (x)")


def test_final_stat_and_seeds(tmp_path):
    from harbinger.fuzz.rig import collect_seeds, final_stat
    log = "#2 INITED cov: 179 ft: 180\n#99 DONE cov: 181 ft: 182\nstat::number_of_executed_units: 24017\n"
    assert final_stat(log, "cov") == 181
    assert final_stat(log, "stat::number_of_executed_units") == 24017
    assert final_stat("nothing", "cov") is None
    src = tmp_path / "src"
    (src / "testbed").mkdir(parents=True)
    (src / "testbed" / "a.icc").write_bytes(b"x")
    (src / "testbed" / "b.txt").write_bytes(b"y")
    r = Recipe(project="p", repo="r", oss_fuzz_project="p", library_sources=[], include_dirs=[], harnesses=[],
               seeds=["testbed/*.icc"])
    d = collect_seeds(r, src, tmp_path / "seeds")
    assert [p.name for p in d.iterdir()] == ["a.icc"]


def test_lcms_recipe_has_seeds():
    r = Recipe.load(Path("configs/fuzz/lcms.yaml"))
    assert r.seeds and len(r.harnesses) == 15


def test_base_name_handles_cpp_symbols():
    from harbinger.fuzz.rig import base_name
    assert base_name("foo") == "foo"
    assert base_name("hb_buffer_t::sort(unsigned int, unsigned int, int (*)(hb_glyph_info_t const*))") == "sort"
    assert base_name("OT::OffsetTo<OT::Coverage, OT::IntType<unsigned short, 2u>, true>::sanitize<>(hb_sanitize_context_t*) const") == "sanitize"
    assert base_name("OT::TupleVariationHeader::calculate_scalar(int const*) const") == "calculate_scalar"
    assert base_name("OT::IntType<unsigned short, 2u>::operator unsigned short() const") == "operator unsigned short"


def _tree(tmp_path):
    src = tmp_path / "src"
    (src / "lib" / "hll").mkdir(parents=True)
    (src / "fuzz").mkdir()
    (src / "lib" / "analyze.c").write_text('#include "hll/hll.c"\nint a;\n')
    (src / "lib" / "hll" / "hll.c").write_text("int h;\n")
    (src / "lib" / "util.c").write_text("int u;\n")
    (src / "lib" / "hll" / "util.c").write_text("int u2;\n")  # same file name, other directory
    (src / "fuzz" / "fz.c").write_text("int LLVMFuzzerTestOneInput;\n")
    (src / "example.c").write_text("int e;\n")
    return src


def test_included_sources_are_not_compiled_twice(tmp_path):
    src = _tree(tmp_path)
    r = Recipe(project="o/p", repo="", oss_fuzz_project="p", include_dirs=["lib"], harnesses=["fz"],
               library_sources=["lib/*.c", "lib/hll/*.c"], harness_dir="fuzz",
               harness_sources={"fz": ["example.c", "missing.c"]})
    cmds = compile_commands(r, src, src / "fuzz", tmp_path / "b")
    compiled = [c[c.index("-c") + 1] for c in cmds if "-c" in c]
    assert str(src / "lib" / "hll" / "hll.c") not in compiled  # pulled in by analyze.c
    objs = [c[-1] for c in cmds if "-c" in c]
    assert len(set(objs)) == len(objs) == 3  # lib/util.c and lib/hll/util.c keep separate objects
    link = cmds[-1]
    assert str(src / "example.c") in link and not any("missing.c" in x for x in link)


def test_prepare_runs_once_and_seed_cap(tmp_path):
    from harbinger.fuzz.rig import PREPARED, collect_seeds, prepare_source
    src = _tree(tmp_path)
    r = Recipe(project="o/p", repo="", oss_fuzz_project="p", include_dirs=[], harnesses=[], library_sources=[],
               prepare=["echo x >> count.txt"], seeds=["lib/*.c"], seed_max_bytes=7)
    assert prepare_source(r, src) and prepare_source(r, src)
    assert (src / "count.txt").read_text() == "x\n" and (src / PREPARED).exists()
    assert not prepare_source(Recipe(**{**r.__dict__, "prepare": ["false"]}), tmp_path)
    (src / "lib" / "big.c").write_text("x" * 100)
    names = {p.name for p in collect_seeds(r, src, tmp_path / "seeds").iterdir()}
    assert names == {"util.c"}  # analyze.c (24 bytes) and big.c are over the cap


def test_ndpi_recipe_loads():
    r = Recipe.load(Path("configs/fuzz/ndpi.yaml"))
    assert r.prepare and "fuzz_ndpi_reader" in r.harness_sources and "libpcap-dev" in r.apt_packages


def test_focus_probe_survives_a_slow_seed_pass(monkeypatch, tmp_path):
    import subprocess

    from harbinger.fuzz import rig
    seeds = tmp_path / "seeds"
    seeds.mkdir()
    (seeds / "a").write_text("x")
    monkeypatch.setattr(rig, "focus_candidates", lambda b, f: [f])

    def slow(*a, **k):
        raise subprocess.TimeoutExpired(a[0], k.get("timeout"))
    monkeypatch.setattr(rig.subprocess, "run", slow)
    assert rig.focus_probe(tmp_path / "bin", seeds, "f", scratch=tmp_path / "s") == 0


def test_runtime_files_land_next_to_the_binaries(tmp_path):
    from harbinger.fuzz.rig import install_runtime_files
    src = tmp_path / "src"
    (src / "lists" / "protocols").mkdir(parents=True)
    for n in ("1_a.list", "100_malware.list", "protocols/x.list"):
        (src / "lists" / n).write_text("x")
    r = Recipe(project="o/p", repo="", oss_fuzz_project="p", include_dirs=[], harnesses=[], library_sources=[],
               runtime_files=[{"from": "lists/[0-9]*.list", "to": "lists", "exclude": "100_*"},
                              {"from": "lists/protocols/*.list", "to": "lists/protocols"}])
    assert install_runtime_files(r, src, tmp_path / "bin") == 2
    assert (tmp_path / "bin" / "lists" / "1_a.list").exists()
    assert (tmp_path / "bin" / "lists" / "protocols" / "x.list").exists()
    assert not (tmp_path / "bin" / "lists" / "100_malware.list").exists()


def test_afl_stat(tmp_path):
    from harbinger.fuzz.rig import afl_stat
    (tmp_path / "fuzzer_stats").write_text("corpus_count      : 242\ncorpus_found      : 114\n")
    assert afl_stat(tmp_path, "corpus_found") == 114 and afl_stat(tmp_path, "nope") is None
    assert afl_stat(tmp_path / "missing", "corpus_found") is None


def test_descendants_finds_grandchildren_in_other_sessions():
    import os
    import subprocess
    import time

    from harbinger.fuzz.rig import descendants
    p = subprocess.Popen(["bash", "-c", "setsid sleep 30 & sleep 30"], start_new_session=True)
    time.sleep(0.5)
    kids = descendants(p.pid)
    assert len(kids) >= 2
    for k in kids:
        os.kill(k, 9)
    p.kill()
    p.wait()


def test_afl_found_counts_finds_not_seeds(tmp_path):
    from harbinger.fuzz.rig import afl_found
    q = tmp_path / "queue"
    q.mkdir()
    for n in ("id:000000,time:0,execs:0,orig:q0", "id:000001,time:0,execs:0,orig:q1",
              "id:000002,src:000000,time:812,execs:90,op:havoc,rep:2,+cov", "id:000003,src:000001,time:900,execs:99,op:flip1,pos:3"):
        (q / n).write_text("x")
    (q / ".state").mkdir()
    assert afl_found(tmp_path) == 2 and afl_found(tmp_path / "missing") == 0


def test_afl_targets_have_bounded_memory():
    from harbinger.fuzz.rig import AFL_ENV
    opts = dict(kv.split("=") for kv in AFL_ENV["ASAN_OPTIONS"].split(":"))
    assert int(opts["quarantine_size_mb"]) <= 64 and int(opts["malloc_limit_mb"]) <= 2048
    assert opts["allocator_may_return_null"] == "1"  # over the limit malloc fails instead of crashing


def test_afl_targets_are_never_reforked():
    """With "-t N+" AFL++ 4.09c times out after the slowest seed's exec_us read as milliseconds (11-88
    ms on nDPI fuzz_process_packet); a re-forked persistent child redoes the harness's one-time
    set-up inside that budget, times out, and so does every child after it (every execution a
    timeout from the first re-fork on). The pool and run_afl both run with AFL_ENV."""
    from pathlib import Path
    from harbinger.fuzz.rig import AFL_ENV, afl_command
    cmd = afl_command(Path("/t/afl"), Path("/t/cmplog"), Path("/s"), Path("/o"), 60)
    auto_timeout = cmd[cmd.index("-t") + 1].endswith("+")
    assert not (auto_timeout and "AFL_FUZZER_LOOPCOUNT" in AFL_ENV)
    assert "AFL_FUZZER_LOOPCOUNT" not in AFL_ENV  # INT_MAX inputs per process, as AFL++'s driver defaults


def _fake_campaign(tmp_path):
    """A stand-in for afl-fuzz: a parent in its own process group whose children sit in sessions of
    their own (as AFL++'s fork servers do), one busy on an input, one waiting."""
    import subprocess
    import sys
    import time

    from harbinger.fuzz.rig import AflPool, descendants
    busy = f"{sys.executable} -c 'while True: pass'"
    p = subprocess.Popen(["bash", "-c", f"setsid {busy} & setsid sleep 60 & wait"], start_new_session=True)
    pool = AflPool({"h": (tmp_path / "a", None, tmp_path / "r")}, tmp_path, tmp_path)
    pool.procs["h"] = p
    pool.order.append("h")
    for _ in range(50):
        kids = descendants(p.pid)
        if len(kids) >= 2:
            break
        time.sleep(0.1)
    return pool, p, kids


def test_pause_stops_a_target_still_running_and_resume_restarts_only_that(tmp_path):
    import time

    from harbinger.fuzz.rig import proc_state
    pool, p, kids = _fake_campaign(tmp_path)
    try:
        time.sleep(0.3)
        pool._pause("h", grace=0.2)
        for _ in range(20):  # a stop signal lands at the next scheduling point
            states = {k: proc_state(k) for k in kids}
            if "R" not in states.values():
                break
            time.sleep(0.05)
        assert sorted(states.values()) == ["S", "T"]  # the busy one stopped, the waiting one left alone
        busy = next(k for k, s in states.items() if s == "T")
        assert pool.held["h"] == [busy]
        pool._resume("h")
        time.sleep(0.2)
        assert proc_state(busy) in ("R", "S") and pool.held["h"] == []
    finally:
        pool._stop("h")
    time.sleep(0.2)
    assert all(proc_state(k) in (None, "Z") for k in kids)


def test_stop_after_afl_fuzz_died_kills_its_orphaned_servers(tmp_path):
    import os
    import signal
    import time

    from harbinger.fuzz.rig import proc_state
    pool, p, kids = _fake_campaign(tmp_path)
    pool._pause("h", grace=0.1)
    os.kill(p.pid, signal.SIGKILL)  # afl-fuzz gone; its fork servers are re-parented, not killed
    p.wait()
    assert all(proc_state(k) not in (None, "Z") for k in kids)
    pool._stop("h")
    time.sleep(0.3)
    assert all(proc_state(k) in (None, "Z") for k in kids)


def test_pool_trials_share_one_runner_budget():
    import importlib.util
    spec = importlib.util.spec_from_file_location("fuzz_rediscovery", Path(__file__).parents[1] / "scripts" / "fuzz_rediscovery.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    # 6 campaigns per runner: max_alive 2 -> 3 trials at a time (was 4 x 2 = 8 on a 7 GB runner)
    assert m.pool_trials_at_once(6, 2) == 3 and m.pool_trials_at_once(6, 3) == 2
    assert m.pool_trials_at_once(1, 3) == 1
