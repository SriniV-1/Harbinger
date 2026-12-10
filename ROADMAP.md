# Roadmap

Working list for Foresight. Pick the first unchecked item, finish it with tests, update this file, push.
MVP demo target: **January 18, 2027**. First sealed forecast: **Monday, December 21, 2026**.

## Phase 1: code horizon (forecast where the next security bug lands)

- [x] OSV + blobless git pipeline, file-level features, leakage tests
- [x] Walk-forward backtest vs two baselines (results/backtest_summary.md)
- [x] Sealed weekly forecast: manifest hashes, OpenTimestamps proof, scorer, scoreboard, weekly GitHub Action
- [ ] Candidate filter: per project, only languages that have had security fixes (drop build/release scripts such as `share/util/release.py`)
- [x] Map fix commits to the C/C++ functions they changed (`foresight/data/functions.py`, git `diff=cpp` hunk headers). Early check: in gpac, 8 of 25 fixes touched a function fixed before; harfbuzz header-heavy C++ only resolves 17 of 86 fixes, so needs a real parser
- [ ] Function inventory at each cutoff (tree-sitter or ctags over the blobs at that commit), then function-level forecasts
- [ ] Richer features: complexity (lizard), fuzz-target reachability (OSS-Fuzz build files), recent refactors, author tenure
- [ ] Ranking objective (LightGBM lambdarank per project) and isotonic calibration; compare in backtest
- [ ] Expand to 50 projects; add GitHub Security Advisories (CVE-labelled) beyond OSS-Fuzz
- [ ] Backtest report with calibration plot and per-project breakdown
- [ ] First live sealed forecast committed by the Action on Dec 21 (needs repo Actions enabled)

## Phase 2: network horizon (war-game the network)

- [ ] Asset graph schema (hosts, accounts, services, software, crown jewels)
- [ ] GOAD practice network config, or a smaller simulated AD graph for CI
- [ ] Simulated attacker: shortest-path baseline, then LLM/RL attacker policy
- [ ] Route probability per crown jewel; compare to BloodHound-style shortest paths

## Phase 3: live horizon (next move and decoys)

- [ ] Next-step model over ATT&CK techniques and hosts, trained on simulated intrusions
- [ ] Decoy placement on predicted path; catch rate vs random placement
- [ ] Replay engine for recorded intrusions

## Phase 4: demo

- [ ] Web app: forecast map, code-risk view, live replay, scoreboard
- [ ] One-command demo mode on recorded data
- [ ] 60-second demo video and LinkedIn launch post (Jan 18)
