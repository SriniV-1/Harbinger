#!/usr/bin/env bash
# Long fuzzing experiments, in order. Each step is resumable (finished bugs are skipped),
# so a work session can relaunch this after the container stops background jobs:
#   nohup scripts/run_fuzz_queue.sh >> /tmp/fuzzqueue.log 2>&1 &
set -euo pipefail
cd "$(dirname "$0")/.."
PY=${PY:-/home/user/.venv/bin/python}
# 1. three-arm rediscovery: no focus, top-5 forecast, oracle
$PY scripts/fuzz_rediscovery.py --recipe configs/fuzz/lcms.yaml --seconds 600 --trials 3
# 2. the closed loop on the same bugs and budget
$PY scripts/fuzz_rediscovery.py --recipe configs/fuzz/lcms.yaml --seconds 600 --trials 3 --arms loop --tag loop --slice 60
