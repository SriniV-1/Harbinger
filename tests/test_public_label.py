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
