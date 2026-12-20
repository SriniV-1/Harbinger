# Rediscovering known bugs: harfbuzz/harfbuzz

Each known OSS-Fuzz bug is fuzzed on the version just before its fix: 3 trials x 14400s per arm, same harness and seeds in every arm. 'Forecast' aims libFuzzer (-focus_function) at the top forecast functions from before the fix (up to 5, budget split evenly, shared corpus), skipping functions every seed input already runs; 'oracle' aims at the bug's own crash frame (an upper bound). libFuzzer runs in fork mode and keeps going after crashes, so shallow bugs in old versions do not end a trial. 'loop' is the closed loop: 60-second focused slices over the top forecast functions, each slice given to the function where a crash is still most likely after the fuzzing evidence so far. 'hybrid' alternates plain slices (half the time) with the forecast arm's aimed slices on one corpus. 'afl' is plain AFL++ with CmpLog (one process); 'afl2' two AFL++ processes sharing a queue; 'afl_aim' AFL++ plus libFuzzer slices aimed at the forecast (two processes), sharing inputs both ways.

| arm | trials | rediscovered | other crash kinds | rate |
|---|---|---|---|---|
| none | 21 | 0 | 3.0 | 0% |
| afl | 21 | 0 | 5.0 | 0% |
| afl4 | 21 | 0 | 8.0 | 0% |
| afl2 | 21 | 0 | 4.0 | 0% |
| afl_aim | 21 | 0 | 3.0 | 0% |
| forecast | 21 | 0 | 8.0 | 0% |
| oracle | 21 | 0 | 1.0 | 0% |
| loop | 21 | 0 | 0.0 | 0% |

Distinct bugs rediscovered at least once: none 0, afl 0, afl4 0, afl2 0, afl_aim 0, forecast 0, oracle 0, loop 0 (of 7 bugs run).

## How close each approach got

Share of the fuzzer's final inputs that run the buggy function (higher = closer to the bug), mean over bugs; then, bug by bug, how often the approach beat plain fuzzing.

| arm | mean closeness | bugs closer than none | bugs further | sign-test p |
|---|---|---|---|---|
| none | 0.300 | - | - | - |
| afl | 0.260 | 1 | 6 | 0.12 |
| afl4 | 0.269 | 3 | 4 | 1.00 |
| afl2 | 0.273 | 2 | 5 | 0.45 |
| afl_aim | 0.292 | 3 | 4 | 1.00 |
| forecast | 0.318 | 6 | 1 | 0.12 |
| oracle | 0.560 | 7 | 0 | 0.02 |
| loop | 0.293 | 5 | 2 | 0.45 |

## Per bug

- OSV-2023-458 (2023-06-04, Invalid-free, hb_free_impl <- _free_compiled_subset_glyphs <- subset): harness hb-subset-fuzzer; forecast focus `_populate_subset_glyphs | create | hb_resolve_graph_overflows | process_op | _glyf_add_gid_and_children | subset | assign_spaces | _create_font_for_instancing | recurse | map_coords | intersects | hb_plan_subset_cff_fdselect | intersects_class | compute_effective_value_formats | sanitize_values_stride_unsafe | plan_subset_encoding | will_overflow | sort_shortest_distance | serialize | copy_values | hb_subset_input_pin_axis_location | remap`; bug frame rank 28 of 5390 in forecast. Found: none 0/3, afl 0/3, afl4 0/3, afl2 0/3, afl_aim 0/3, forecast 0/3, oracle 0/3, loop 0/3
- OSV-2023-137 (2023-03-02, Heap-buffer-overflow READ 1, get_population <- sanitize <- dispat): harness hb-subset-fuzzer; forecast focus `will_overflow | hb_resolve_graph_overflows | serialize_subset | serialize | set_current_str | hb_parse_double | hb_plan_subset_cff_fdselect | intersects | subset | remap | intersects_class | closure_forV1 | intersected_classes | create | add_strike | closure_V0palette_indices | sanitize | plan_subset_encoding | is_lookup_visited | flatten`; bug frame rank 65 of 5240 in forecast. Found: none 0/3, afl 0/3, afl4 0/3, afl2 0/3, afl_aim 0/3, forecast 0/3, oracle 0/3, loop 0/3
- OSV-2023-160 (2023-03-08, Global-buffer-overflow READ 2, apply_deltas_to_points): harness hb-draw-fuzzer; forecast focus `get_delta | unpack_points | hb_parse_double | evaluate | cff2_cs_interp_env_t | apply_deltas_to_points | sanitize`; bug frame rank 57 of 5240 in forecast. Found: none 0/3, afl 0/3, afl4 0/3, afl2 0/3, afl_aim 0/3, forecast 0/3, oracle 0/3, loop 0/3
- OSV-2023-222 (2023-03-25, Heap-buffer-overflow READ 2, hb_subset_plan_t <- hb_subset_plan_create_or_fail <- hb_subset_or_fail): harness hb-subset-fuzzer; forecast focus `map_coords | will_overflow | hb_resolve_graph_overflows | serialize_subset | serialize | set_current_str | hb_parse_double | hb_plan_subset_cff_fdselect | intersects | subset | remap | intersects_class | closure_forV1 | intersected_classes | create | add_strike | closure_V0palette_indices | sanitize | collect_feature_substitutes_with_variations | hb_ot_var_normalize_coords | plan_subset_encoding | is_lookup_visited | flatten`; bug frame rank 44 of 5240 in forecast. Found: none 0/3, afl 0/3, afl4 0/3, afl2 0/3, afl_aim 0/3, forecast 0/3, oracle 0/3, loop 0/3
- OSV-2023-930 (2023-09-28, Heap-buffer-overflow READ 2, decompile_tuple_variations <- subset): harness hb-subset-fuzzer; forecast focus `_populate_subset_glyphs | create | serialize | hb_plan_subset_cff_fdselect | copy | _create_font_for_instancing | plan_subset_charset | intersected_class_glyphs | intersects_class | subset | glyph_for_gid | ClassDef_remap_and_serialize | plan_subset_encoding | process_op | intersected_classes | remap | flatten | init | _glyf_add_gid_and_children | collect_sids_in_dicts | hb_resolve_graph_overflows | langsys_collect_features | script_collect_features`; bug frame rank 33 of 5484 in forecast. Found: none 0/3, afl 0/3, afl4 0/3, afl2 0/3, afl_aim 0/3, forecast 0/3, oracle 0/3, loop 0/3
- OSV-2023-376 (2023-05-05, UNKNOWN WRITE, subset <- dispatch <- GPOS_imp): harness hb-subset-fuzzer; forecast focus `_populate_subset_glyphs | create | hb_resolve_graph_overflows | process_op | _glyf_add_gid_and_children | subset | assign_spaces | _create_font_for_instancing | recurse | map_coords | intersects | hb_plan_subset_cff_fdselect | intersects_class | compute_effective_value_formats | sanitize_values_stride_unsafe | plan_subset_encoding | will_overflow | sort_shortest_distance | serialize | copy_values | hb_subset_input_pin_axis_location | remap`; bug frame rank 28 of 5390 in forecast. Found: none 0/3, afl 0/3, afl4 0/3, afl2 0/3, afl_aim 0/3, forecast 0/3, oracle 0/3, loop 0/3
- OSV-2023-323 (2023-04-18, Heap-buffer-overflow WRITE 2, serialize <- subset): harness hb-subset-fuzzer; forecast focus `_populate_subset_glyphs | create | hb_resolve_graph_overflows | process_op | _glyf_add_gid_and_children | subset | assign_spaces | _create_font_for_instancing | recurse | _get_hb_font_with_variations | map_coords | intersects | hb_plan_subset_cff_fdselect | intersects_class | compute_effective_value_formats | sanitize_values_stride_unsafe | plan_subset_encoding | will_overflow | sort_shortest_distance | serialize | copy_values | hb_subset_input_pin_axis_location | remap`; bug frame rank 28 of 5390 in forecast. Found: none 0/3, afl 0/3, afl4 0/3, afl2 0/3, afl_aim 0/3, forecast 0/3, oracle 0/3, loop 0/3

Skipped (no harness built): OSV-2026-53, OSV-2026-53, OSV-2026-53
