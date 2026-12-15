# Wrong fix-commit detector

Rule fixed before scoring (see `harbinger/labels/wrong_commit.py`). Applied to 1,223 (OSS-Fuzz bug, OSV fix commit) pairs in 24 projects.

## Against reviewed labels

40 reviewed ambiguous fixes, 14 judged wrong commits. Small sample: treat precision and recall as rough.

| rule | flagged | true pos | false pos | missed | precision | recall |
|---|---|---|---|---|---|---|
| flag_rule | 14 | 8 | 6 | 6 | 57% | 57% |
| flag_strict | 15 | 8 | 7 | 6 | 53% | 57% |

## On every pair

- base rule flags 339 of 1,223 (27.7%)
- strict rule flags 364 (29.8%)
- crash frame named somewhere in diff or message: 46.5%
- message speaks of a fuzz/sanitizer bug: 57.9%

By project (strict rule share flagged):

- wolfssl/wolfssl: 100%
- bellard/quickjs: 86%
- unicorn-engine/unicorn: 78%
- AcademySoftwareFoundation/openexr: 54%
- curl/curl: 45%
- libjxl/libjxl: 44%
- openthread/openthread: 42%
- assimp/assimp: 37%
- radare/radare2: 36%
- seladb/PcapPlusPlus: 33%
- fluent/fluent-bit: 30%
- mruby/mruby: 29%
- LibreDWG/libredwg: 27%
- mm2/Little-CMS: 27%
- VirusTotal/yara: 26%
- ntop/nDPI: 25%
- Blosc/c-blosc2: 24%
- samtools/htslib: 23%
- gpac/gpac: 20%
- harfbuzz/harfbuzz: 11%
- cisco/openh264: 11%
- OpenSC/OpenSC: 10%
- file/file: 8%
- espeak-ng/espeak-ng: 5%

Wrong commits the strict rule misses: OSV-2020-1133, OSV-2020-75, OSV-2021-1644, OSV-2023-397, OSV-2025-145, OSV-2026-867

Real fixes it flags: OSV-2020-1809 (patched_not_crash), OSV-2021-1410 (patched_not_crash), OSV-2021-443 (patched_not_crash), OSV-2021-778 (patched_not_crash), OSV-2023-151 (patched_not_crash), OSV-2026-1123 (patched_not_crash), OSV-2026-767 (patched_not_crash)
