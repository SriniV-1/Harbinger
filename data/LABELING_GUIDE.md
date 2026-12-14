# Root-cause labeling guide

One row per (vulnerability, fix commit) in `root_cause_labels.csv`. Each review uses the
packet in `results/labels/packets/`: crash type, the sanitizer's top crash frames, the functions
the patch touched, and the patch itself.

**root_function** is the function whose code was wrong, judged from the patch's intent:
the missing check, the wrong bound, the stale pointer. It is not where the sanitizer fired.

**relation** says where that function sits:
- `crash_frame`: it is one of the crash frames, and the patch fixes it there.
- `caller_of_crash`: it calls into the crashing code and should have validated input first.
- `patched_not_crash`: the patch fixes it, but it is not a crash frame (a wrong reset, a bad
  length saved earlier, an inlined callee).
- `elsewhere`: the defect is in a function neither patched nor in the crash state.
- `wrong_commit`: the OSV fix commit does not fix this crash (unrelated feature, cleanup, or a
  batch of other fixes). root_function then names the crashing function, as the best available guess.

**confidence**: `high` when the patch plainly fixes the defect; `medium` when it is inferred from
names and commit messages; `low` when it is a guess.

**reviewer**: `claude-review-v1` for the first pass. A human spot-check should overwrite this
field with the reviewer's name. Labels with a `wrong_commit` relation should be excluded from
training rather than relabeled until the true fix commit is found.
