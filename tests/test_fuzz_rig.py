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
