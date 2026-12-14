import pandas as pd

from harbinger.labels.root_cause import agreement, frame_function, parse_crash, CrashInfo

DETAILS = """OSS-Fuzz report: https://bugs.chromium.org/p/oss-fuzz/issues/detail?id=11196

```
Crash type: Heap-buffer-overflow READ 1
Crash state:
read_bits_16
decode_number
do_uncompress_block
```
"""


def test_parse_crash():
    t, frames = parse_crash(DETAILS)
    assert t == "Heap-buffer-overflow READ 1"
    assert frames == ["read_bits_16", "decode_number", "do_uncompress_block"]
    assert parse_crash("no crash here") == ("", [])


def test_frame_function():
    assert frame_function("hb_ot_layout::Lookup::apply") == "apply"
    assert frame_function("png_read_row.cold.1") == "png_read_row"


def test_agreement_flags_crash_site_vs_patch_site():
    fm = pd.DataFrame({"sha": ["a", "a", "b"], "path": ["x.c"] * 3,
                       "name": ["decode_number", "helper", "other"], "side": ["both"] * 3})
    fixes = pd.DataFrame({"vuln_id": ["V1", "V2"], "commit": ["a", "b"]})
    crashes = {"V1": CrashInfo("V1", "UAF", ["read_bits_16", "decode_number"]),
               "V2": CrashInfo("V2", "UAF", ["read_bits_16"])}
    a = agreement(fm, fixes, crashes).set_index("vuln_id")
    assert a.loc["V1", "crash_frame_patched"] and not a.loc["V1", "top_frame_patched"]
    assert a.loc["V1", "first_patched_frame"] == "decode_number"
    assert not a.loc["V2", "crash_frame_patched"]


def test_label_file_is_valid():
    from pathlib import Path

    from harbinger.labels.root_cause import RELATIONS, load_labels
    d = load_labels(Path("data/root_cause_labels.csv"))
    assert len(d) >= 20
    assert set(d["relation"]) <= set(RELATIONS)
    assert d["sha"].notna().all() and not d.duplicated(["vuln_id", "sha"]).any()
