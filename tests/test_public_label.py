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
