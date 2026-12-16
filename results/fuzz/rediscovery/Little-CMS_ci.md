# Rediscovering known bugs: mm2/Little-CMS

Each known OSS-Fuzz bug is fuzzed on the version just before its fix: 3 trials x 600s per arm, same harness and seeds in every arm. 'Forecast' aims libFuzzer (-focus_function) at the top forecast functions from before the fix (up to 5, budget split evenly, shared corpus), skipping functions every seed input already runs; 'oracle' aims at the bug's own crash frame (an upper bound). libFuzzer runs in fork mode and keeps going after crashes, so shallow bugs in old versions do not end a trial. 'loop' is the closed loop: 60-second focused slices over the top forecast functions, each slice given to the function where a crash is still most likely after the fuzzing evidence so far.

