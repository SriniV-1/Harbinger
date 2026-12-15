# Fuzz campaign: mm2/Little-CMS

Source 5fc56f3e9890, oss-fuzz df9c4a735d67, 2026-12-15. 15 harnesses built; 7 (harness, target) pairs x 300s per arm, 4 parallel.

**Unreviewed. Do not report anything without Srini's go-ahead.**

Targets (top 5 reachable by forecast): cmsCloseProfile, WriteHeader, cmsReadTag, ParseIT8, InSymbol. No harness's seeds reach: none.

Distinct crash buckets: focused 0, unfocused 0, focused-only 0, unfocused-only 0.

### Focused: 7 runs, 0 crashed, 0 distinct buckets

- cms_postscript_fuzzer focus=cmsCloseProfile: cov 1533, no crash
- cms_transform_fuzzer focus=cmsCloseProfile: cov 1251, no crash
- cmsIT8_load_fuzzer focus=WriteHeader: cov 441, no crash
- cms_profile_fuzzer focus=cmsReadTag: cov 539, no crash
- cms_postscript_fuzzer focus=cmsReadTag: cov 1539, no crash
- cmsIT8_load_fuzzer focus=ParseIT8: cov 426, no crash
- cmsIT8_load_fuzzer focus=InSymbol: cov 414, no crash

### Unfocused (control): 7 runs, 0 crashed, 0 distinct buckets

- cms_postscript_fuzzer focus=-: cov 1552, no crash
- cms_transform_fuzzer focus=-: cov 1269, no crash
- cmsIT8_load_fuzzer focus=-: cov 443, no crash
- cms_profile_fuzzer focus=-: cov 583, no crash
- cms_postscript_fuzzer focus=-: cov 1543, no crash
- cmsIT8_load_fuzzer focus=-: cov 445, no crash
- cmsIT8_load_fuzzer focus=-: cov 435, no crash

