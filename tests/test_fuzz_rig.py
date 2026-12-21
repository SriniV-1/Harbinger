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
