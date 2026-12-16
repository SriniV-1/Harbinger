# Rediscovering known bugs: harfbuzz/harfbuzz

Each known OSS-Fuzz bug is fuzzed on the version just before its fix: 3 trials x 600s per arm, same harness and seeds in every arm. 'Forecast' aims libFuzzer (-focus_function) at the top forecast functions from before the fix (up to 5, budget split evenly, shared corpus), skipping functions every seed input already runs; 'oracle' aims at the bug's own crash frame (an upper bound). libFuzzer runs in fork mode and keeps going after crashes, so shallow bugs in old versions do not end a trial. 'loop' is the closed loop: 60-second focused slices over the top forecast functions, each slice given to the function where a crash is still most likely after the fuzzing evidence so far.

| arm | trials | rediscovered | other crash kinds | rate |
|---|---|---|---|---|
| none | 9 | 0 | 6.0 | 0% |
| forecast | 9 | 0 | 3.0 | 0% |
| oracle | 9 | 0 | 0.0 | 0% |
| loop | 9 | 0 | 5.0 | 0% |

Distinct bugs rediscovered at least once: none 0, forecast 0, oracle 0, loop 0 (of 3 bugs run).

## Per bug

- OSV-2022-401 (2022-05-06, UNKNOWN READ, subset <- hb_subset_plan_execute_or_fail): harness hb-subset-fuzzer; forecast focus `intersected_coverage_glyphs | intersected_coverage_glyphs | intersected_coverage_glyphs | hb_set_next | intersects_class`; bug frame rank 30 of 4571 in forecast. Found: none 0/3, forecast 0/3, oracle 0/3, loop 0/3
- OSV-2022-457 (2022-06-07, Heap-buffer-overflow READ 2, collect_glyph_to_sid_map <- plan_subset_charset <- create): harness hb-subset-fuzzer; forecast focus `intersected_coverage_glyphs | intersected_coverage_glyphs | intersected_coverage_glyphs | hb_set_next | intersects_class`; bug frame rank 4 of 4571 in forecast. Found: none 0/3, forecast 0/3, oracle 0/3, loop 0/3
- OSV-2022-613 (2022-07-23, UNKNOWN READ, map_coords <- hb_ot_var_normalize_variations): harness hb-shape-fuzzer; forecast focus `evaluate | evaluate | set_with_hash | evaluate`; bug frame rank 876 of 4721 in forecast. Found: none 0/3, forecast 0/3, oracle 0/3, loop 0/3

Skipped (no harness's seeds reach the crash state): OSV-2023-323, OSV-2023-372, OSV-2023-376, OSV-2023-379, OSV-2023-458, OSV-2023-551, OSV-2023-739, OSV-2023-930, OSV-2023-1272, OSV-2025-550, OSV-2026-53, OSV-2026-121, OSV-2022-1209, OSV-2023-27, OSV-2023-137, OSV-2023-160, OSV-2023-160, OSV-2023-170, OSV-2023-222
