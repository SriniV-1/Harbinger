# Pre-registered test: does the adaptive harness scheduler beat plain interleaving?

Written 2026-12-24, before any run on the projects below, so the result cannot be the product of repeated looks.

**Background.** On Little-CMS and nDPI (matched runs, `scheduling.md`) the adaptive loop (`afl_adapt`) ranked first, 34/278 trials vs 32/278 for even interleaving (`afl_rr`), p = 0.81. Those two projects are now exploratory data and are not part of this test.

**New projects (confirmatory):** OpenSC and c-blosc2, chosen for having many in-tree OSS-Fuzz harnesses and OSS-Fuzz bugs published since 2022, before looking at any fuzzing result on them. If one cannot be built reliably, it is replaced by PcapPlusPlus, and the replacement is recorded here before its runs start.

**Benchmark:** every OSV OSS-Fuzz bug of those projects fixed since 2022-01-01 that has a harness in the fixed version, each fuzzed on the parent of its fix commit with the forecasts made before the fix (same `.cache/crash_preds.pkl` model as the earlier projects). Bugs that fail to build are dropped for every arm alike and listed.

**Arms (all five, same rig, one request per project):** afl_adapt, afl_rr, afl_rr_pick, afl_all, afl_pick. 1800 s per trial, 6 trials per bug and arm, split_arms, max_alive 3, AFL++ settings as of this commit.

**Primary outcome:** trials that re-find the bug (`found`).

**Primary test (one):** afl_adapt vs afl_rr, Mantel-Haenszel (CMH with continuity correction) stratified by bug, pooled over the two new projects, two-sided, alpha 0.05 (`scripts/compare_arms.py`).

**Secondary (reported, not used for the main claim):** afl_adapt vs each other arm; distinct bugs found; bug-harness time share; median time to find; the same tests pooled with Little-CMS and nDPI.

**Reporting:** all arms and bugs are reported whatever the outcome. Re-runs are allowed only for jobs that crash or lose their runner, and are listed.
