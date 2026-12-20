from types import SimpleNamespace

from scripts import fuzz_rediscovery as fr


def test_only_osv_listed_crashes_are_named():
    fr.KNOWN[:] = [["cmsReadTag", "ReadICC"]]
    listed = SimpleNamespace(kind="Heap-buffer-overflow", frames=["cmsReadTag", "ReadICC", "main"])
    other = SimpleNamespace(kind="Heap-buffer-overflow", frames=["secret_fn", "caller", "main"])
    assert fr.public_label(listed) == "cmsReadTag <- ReadICC"
    lab = fr.public_label(other)
    assert lab.startswith("unlisted-") and "secret_fn" not in lab
    assert fr.public_label(other) == lab  # stable id, so repeat sightings still line up
    log = fr.crash_log([(5.0, other), (9.0, listed)])
    assert "secret_fn" not in log and "cmsReadTag" in log


def test_fork_mode_quotes_cpp_focus_names(monkeypatch, tmp_path):
    from harbinger.fuzz import rig
    monkeypatch.setattr(rig, "resolve_focus", lambda b, f: "ns::f(int const*) const")
    fork = rig.fuzz_command(tmp_path / "bin", tmp_path, tmp_path, 10, "f", keep_going=True)
    plain = rig.fuzz_command(tmp_path / "bin", tmp_path, tmp_path, 10, "f", keep_going=False)
    assert "-focus_function='ns::f(int const*) const'" in fork
    assert "-focus_function=ns::f(int const*) const" in plain


def test_closeness_table_counts_wins_against_plain_fuzzing():
    import pandas as pd
    ran = pd.DataFrame({"vuln_id": ["a", "a", "b", "b"], "arm": ["none", "oracle"] * 2,
                        "bug_reach_end": [0.1, 0.3, 0.2, 0.4]})
    t = "\n".join(fr.closeness_table(ran))
    assert "| oracle | 0.350 | 2 | 0 |" in t


def test_focus_budget_weights_by_probability():
    even = fr.focus_budget(["a", "b"], {"a": 0.9, "b": 0.1}, 1000, weighted=False)
    assert even == [500, 500]
    w = fr.focus_budget(["a", "b"], {"a": 0.9, "b": 0.1}, 1000, weighted=True)
    assert w[0] > w[1] >= 250 and abs(sum(w) - 1000) <= 2


def test_hybrid_plan_interleaves_plain_slices():
    foci, segs = fr.hybrid_plan(["a", "b"], [2400, 1200])
    assert foci == [None, "a", None, "b"]
    assert segs == [900, 1200, 900, 600]  # half plain, aimed keeps its 2:1 weighting
    assert sum(segs) == 3600


def test_value_profile_flag():
    from pathlib import Path
    from harbinger.fuzz import rig
    rig.ENGINE["value_profile"] = True
    try:
        cmd = rig.fuzz_command(Path("/bin/true"), Path("c"), Path("a"), 10, None)
        assert "-use_value_profile=1" in cmd
    finally:
        rig.ENGINE["value_profile"] = False
    assert "-use_value_profile=1" not in rig.fuzz_command(Path("/bin/true"), Path("c"), Path("a"), 10, None)


def test_rare_score_prefers_thinly_reached_functions():
    assert fr.rare_score(0.2, 0.9) < fr.rare_score(0.1, 0.1)
    assert fr.rare_score(0.3, 0.0) == 0.3 and fr.rare_score(0.3, 1.5) == 0.0


def test_afl_crash_time_and_command():
    from pathlib import Path
    from harbinger.fuzz import rig
    assert rig.afl_crash_time("id:000000,sig:06,src:000012,time:15134,execs:5758,op:havoc") == 15.1
    assert rig.afl_crash_time("README.txt") is None
    cmd = rig.afl_command(Path("a"), Path("c"), Path("s"), Path("o"), 60)
    assert cmd[:3] == ["afl-fuzz", "-V", "60"] and "-c" in cmd and cmd[-2:] == ["--", "a"]


def test_pick_shares():
    s = fr.pick_shares({"a": 3.0, "b": 1.0, "c": 0.0})
    assert abs(sum(s.values()) - 1) < 1e-9 and s["a"] > s["b"] > s["c"] > 0
    assert fr.pick_shares({"a": 0.0, "b": 0.0}) == {"a": 0.5, "b": 0.5}


def test_harness_prior_range():
    assert fr.harness_prior(0.0, 0.2) == 0.05 and abs(fr.harness_prior(0.2, 0.2) - 0.5) < 1e-12
    assert fr.harness_prior(0.1, 0.0) == 0.05


def test_afl_run_time(tmp_path):
    from harbinger.fuzz import rig
    assert rig.afl_run_time(tmp_path) == 0
    (tmp_path / "fuzzer_stats").write_text("start_time        : 1\nrun_time          : 187\nexecs_done : 5\n")
    assert rig.afl_run_time(tmp_path) == 187
