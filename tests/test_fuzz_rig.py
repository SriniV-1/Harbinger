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
