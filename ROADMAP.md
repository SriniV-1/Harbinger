# Roadmap

Working list for Harbinger. Pick the first unchecked item, finish it with tests, update this file, push.
No timeline (Srini, Dec 14): build the most ambitious version we can in roughly a month.

## North star: find real, previously unknown bugs with the forecasts

The strongest proof a forecast works is a bug nobody knew about, found because Harbinger pointed at it.
Never report a bug or publish a vulnerability without Srini's explicit go-ahead.

- [x] Crash site vs patch site (`harbinger/labels/root_cause.py`, `scripts/root_cause_report.py`, [report](results/labels/crash_vs_patch.md)): over 1,223 OSS-Fuzz fixes in 24 projects, only 39% of patches touch any function in the sanitizer's crash state (26% touch the top frame). The model is trained on patch sites, but fuzzers find crash sites, so targeting needs both
- [x] Crash-site model (`scripts/run_crash_backtest.py`, [summary](results/functions/crash_summary.md)): label = function named in the top 3 crash frames of an OSS-Fuzz bug fixed in the next 90 days (920 positives, 2.84M forecasts; generic names matching >5 functions skipped). Trained on crash sites, the model finds 27.4% of next crash sites in each project's top 1% of functions (patch-trained model 12.9%, best baseline 12.8%; +14.5 pts, CI +9.8..+19.4) and 52.6% in the top 5%. Per line: 64.3% of crash sites after reading 20% of lines. This is the ranking to aim fuzzers with
- [x] Fuzz-gap map (`scripts/fuzz_gaps.py`, [gaps.md](results/fuzz/gaps.md), latest backtest date 2026-07-01): 21.9% of functions are reachable from any harness; among each project's top 2% by forecast per line, 45.6% (mean over projects). Worst coverage of high-risk code: OpenSC 6%, gpac 9%, curl 12%, wolfssl 16%. Top unreachable targets listed in `results/fuzz/gap_targets.csv`
- [ ] Same map at HEAD (current code) for the live forecast
- [ ] Local fuzzing rig (clang 18 + libFuzzer + ASan/UBSan in this container, CPU only): build one project's oss-fuzz harnesses, run them with coverage focused on forecast top-k functions (`-focus_function`, dictionaries, seeds), triage and dedupe crashes by stack
- [ ] Head-to-head: same CPU budget, focused vs unfocused fuzzing on historical (pre-fix) versions; does focusing on the forecast rediscover known bugs faster?
- [ ] New harnesses for high-risk functions no harness reaches
- [ ] Campaign on current HEAD of several projects; triage, minimize, write private reports (held for Srini's go-ahead)
- [x] Reviewed root-cause labels, first batch ([labels](data/root_cause_labels.csv), [guide](data/LABELING_GUIDE.md)): 22 of the 40 ambiguous packets. The defect sat in a crash frame 4 times, in a caller 2, in a patched non-crash function 10, and 6 OSV 'fix commits' (27%) do not fix the crash at all (unrelated feature or cleanup commits). Since ambiguous cases are ~77% of fixes, a rough estimate is that one in five OSS-Fuzz fix commits in this set is mis-attributed (n=22, wide uncertainty)
- [ ] Second batch: the remaining 18 packets plus 60 more; detect wrong commits automatically (crash frames absent from the patch and from the commit message) and re-run the backtest without them

**Hard mode, free compute only.** No paid APIs or paid cloud: everything runs on CPU in this container or in free GitHub Actions minutes.

## Phase 1: code horizon foundation

- [x] OSV + blobless git pipeline, file-level features, leakage tests
- [x] Walk-forward backtest vs two baselines (results/backtest_summary.md)
- [x] Sealed weekly forecast: manifest hashes, OpenTimestamps proof, scorer, scoreboard, weekly GitHub Action
- [x] Map fix commits to the C/C++ functions they changed (`harbinger/data/functions.py`, git `diff=cpp` hunk headers). Early check: in gpac, 8 of 25 fixes touched a function fixed before; harfbuzz header-heavy C++ only resolves 17 of 86 fixes, so needs a real parser
- [x] Candidate filter: per project, only languages that have had security fixes (drop build/release scripts such as `share/util/release.py`). Backtest: AP 0.058 -> 0.062, but top-1% recall 15.2% -> 13.1% (top 1% is now fewer files; 15 of 533 positives were in never-fixed languages and got dropped). Kept for clean live forecasts; revisit with lambdarank
- [x] Ranking objective (LightGBM lambdarank per project) and isotonic calibration; compare in backtest. Mixed: best top-1% recall (15.1% vs 13.7% classifier) but AP 0.026 vs 0.062 and top-5% 33.8% vs 35.7%. Kept as experimental column (`with_ranker=True`); classifier stays the forecast model. Also fixed a metric bug: top-k recall now ranks within each forecast date, not pooled across dates
- [x] Backtest report with calibration plot and per-project breakdown (`--report-only` rebuilds it from cached predictions)
- [x] Investigate lowest-confidence decile: all 52 'missed' fixes were one fluent-bit commit bumping vendored `lib/onigmo`. Now dropping fix commits touching >20 files (6 of 821 commits, 395 file labels). After: bottom 20% of files had zero fixes; model top-5% recall 39.4% vs churn 38.4%, fix-count 33.8%; ranker 40.1%
- [x] First live sealed forecast committed by the Action on Dec 14, 2026 (15,179 file forecasts, OpenTimestamps proof `forecasts/2026-12-14/manifest.json.ots`); scored after its 90-day horizon in March 2027

## H2: function-level code graphs + GNN

- [x] tree-sitter (C/C++) function inventory at each cutoff (`harbinger/code/`): per-function size, cyclomatic complexity, nesting, loops, memory calls, indexing, pointer ops, casts, gotos, callees. Blobs batch-fetched in one round trip and parsed once per blob id (radare2: 1,897 files, 21.7k functions, ~3 s per snapshot). Note: `ls-tree -l` on a blobless clone downloads every blob one by one; never use it
- [x] Per-snapshot call graph edge lists (name-resolved, file-local first, then global) — `harbinger/code/graph.py`
- [x] Reachability features: distance from `LLVMFuzzerTestOneInput`, entries reaching, fan-in/out, PageRank. 17 of 24 projects ship in-repo harnesses (13-63% of functions reachable at 2025-01-01)
- [x] Harnesses from google/oss-fuzz `projects/<name>/` (matched by `main_repo`, read at the oss-fuzz commit before each cutoff). Fixed macro-swallowed files (`NS_ENTER namespace {...}` parsed as one function; openexr went 0% -> 27% reachable). Now 21 of 24 projects have harnesses
- [x] Sidecar harness repos (`harbinger/code/sidecar.py`): curl/curl-fuzzer, wolfssl/oss-fuzz-targets (cryptofuzz entry + executor + wolfcrypt module only, so virtual `OpX` calls resolve by name), gpac/testsuite `oss-fuzzers/`. All 24 projects now have harnesses: curl 0% -> 24% of functions reachable, wolfssl 0% -> 19%, gpac 0.2% -> 6%. Backtest effect is neutral (top-1% 10.1 -> 10.4%, top-5% 31.1 -> 29.8%, both within noise; effort-aware numbers unchanged)
- [x] oss-fuzz lookup by repo-name fallback (radare2 moved to radareorg). radare2's oss-fuzz folder holds only build files, so reachability stays at 14.6% from its 14 in-repo entries
- [x] Complexity per function (cyclomatic, nesting, loops) from tree-sitter instead of lizard
- [x] Function-level labels: `harbinger/code/fix_map.py` parses pre/post-fix blobs and marks functions overlapping changed lines. 793 of 821 fix commits (96.6%) map to functions (harfbuzz 83/86, was 17/86 with hunk headers)
- [x] Function-level dataset (inventory + graph + file features + function fix history) and LightGBM baseline, walk-forward: 2.84M function-forecasts, 724 positives. AP 0.0076 vs 0.0026 (function fix history), top-5% recall 30.0% vs 29.4%, but top-1% 11.3% vs 12.7% for fix history (`results/functions/summary.md`)
- [x] Cluster-bootstrap CIs (resample project-quarters). Function model beats file history and churn with 95% CIs above 0, but is statistically tied with function fix history and LOC at top 1%/5%. Tuning tries (drop project features; more within-project ranks) moved top-1% by noise-level amounts
- [x] Effort-aware metric (recall after reading X% of lines, in ranked order). Ranking by forecast per line beats every baseline at 20% of code read (34.3% vs 24.6% for fix history then size, +9.7 pts, CI +2.5 to +17.2); tied at 5%. The raw model loses at 5% because it front-loads big functions
- [x] Train on the effort objective directly (`--loc-powers`: training rows weighted by 1/LOC^a). Negative result: neither a=0.5 nor a=1 beats plain 'forecast per line' (at 20% of lines: 32.6% and 33.4% vs 34.3%; at 5%: 9.9% and 11.5% vs 11.0%, all within noise). Dividing a calibrated probability by length is already the right ranking for a line budget, so the plain model stays ([summary_effort_propagated.md](results/functions/summary_effort_propagated.md))
- [x] Hybrid (`harbinger/forecast/hybrid.py`): previously fixed functions (2.3% of functions, 18.5% of future fixes) first, model for the rest. Top-k: 10.6% / 30.3% (vs model 10.4% / 29.8%; still behind 'fix history, then size' at top 1%, 12.7%). Per line it is the best effort-aware ranking: 35.9% of fixed functions after reading 20% of lines (+11.3 pts vs 'fix history, then size', CI +5.3..+18.0), 11.7% at 5% (tied)
- [x] PyTorch Geometric (CPU) GNN over the call graph; walk-forward backtest vs LightGBM. **Negative result (v1)**: GNN top-1% recall 8.8% vs LightGBM 11.3% (CI -5.0..0.0 pts), top-5% 24.7% vs 30.0% (significantly worse). Rank-average ensemble ties LightGBM. `results/functions/gnn_summary_s0.md`
- [x] Graph feature propagation into LightGBM (callers/callees mean+max, 2-hop mean; `harbinger/code/propagate.py`, `--propagate`). Top-5% recall 31.1% (best of any model; +1.7 pts vs function fix history, CI includes 0), top-1% 10.1%. `hop2_mean_f_sec_decay` is the 4th most important feature
- [x] Hybrids (fix-history first; rank blend): rank blend of model + fix history reaches top-5% 32.7% (P(better than fix history)=0.89), still not significant at top 1%
- [x] Found a scoring artifact: tied baseline scores were broken by row order (rows sorted by LOC), so 'fix history' secretly included a size tiebreak (12.7% -> 10.1% top-1%, 29.4% -> 18.1% top-5% when ties are random). Metrics now break ties at random; 'fix history, then size' is an explicit baseline. min_child_samples=20 did not help
- [-] (parked) Beat 'fix history, then size' at top 1% (currently 10.4% vs 12.7%, CI -5.9..+0.6). Why it is hard: 2.3% of functions have a past fix, so the whole top 1% sits inside that tier, which holds only 134 future fixes to learn from. Tried (rules picked on early quarters, judged on later ones, `scripts/eval_top1_tier.py`): tier then model (7.1% vs 9.4% late), separate tier-only LightGBM (`--tier-model`; 7.1%), tier model + size (9.4%, exactly tied). Next idea: features that only exist for fixed functions (time since last fix, fix type, whether the last fix was a partial patch)
- [x] Ablation (`--drop reach|graph`, `scripts/eval_ablation.py`, [ablation.md](results/functions/ablation.md)): removing fuzz reachability or every call-graph feature changes nothing measurable (all diffs within +/-1 pt, CIs straddle 0). The function-level signal comes from code metrics plus file and function history; the graph is not yet earning its cost. Note: neighbor fix history (callee/caller fix counts and decay) was already among the removed features, so history-carrying graph signals are covered by this result too

## H3: attacker vs defender self-play

- [x] Network emulator (`harbinger/netsim/`): DMZ/workstation/server/DC zones, services with exploit and noise probabilities (`exploit_bias` hook for H2 risk), admin rights, cached-credential sessions, honey hosts and honey credentials; seeded generator
- [x] Attackers: random (6% win), greedy (86%), BloodHound-style planner with Dijkstra over hosts+accounts and replanning (87%); a honey credential on the entry host catches the planner >80% of the time
- [x] PPO-trained attacker policy (`harbinger/netsim/learned.py`): MLP scores each legal action from observable features; softmax over actions
- [x] Defender: decoy placement (random, busiest, predicted next moves, Stackelberg greedy best response). 30 held-out networks: with 5 decoys, Stackelberg catches 73.9% of attacks (attacker wins 89.7% -> 22.9%) vs 12.9% random, 8.7% busiest-host, 37.9% predicted-moves. Caveat: known attacker population (`results/netsim/decoy_summary.md`)
- [x] Next-move forecaster (`harbinger/netsim/forecaster.py`, `scripts/run_next_move.py`, [summary](results/netsim/next_move_summary.md)): LightGBM over every legal action (18 action features + 10 history features), trained on planner+greedy intrusions on 40 networks, tested on 20 new networks. Against the PPO-trained attacker it never saw: next host in top 3 86.1% (best heuristic 63.4%, uniform 16.1%), next action top-1 44.2%. Planner: 87.5% host top-1. Random attacker stays unpredictable (top-3 15.9% vs 14.5% uniform), as it should. Assumes the defender sees attacker actions
- [x] Partial telemetry + intervals over whole intrusions: the defender sees each attacker action with probability 70/50/30% and ranks moves legal from the state it can infer (model retrained per level). Unseen PPO attacker, next host top-3: 86.1% [79.6, 91.4] all seen -> 82.8% (70%) -> 80.5% (50%) -> 76.8% [70.0, 82.6] (30%); best heuristic 63.4% -> 53.9%. Planner 97.8% -> 75.3%
- [x] Live defense (`harbinger/netsim/live_defense.py`, `scripts/run_live_defense.py`, [summary](results/netsim/live_defense_summary.md)): re-arm k tripwires on the forecast next hosts after each observed action (defender sees 50% of actions; tripwire fires 50% of the time). 20 new networks, 200 intrusions per cell. Unseen PPO attacker, k=3: caught 84.0% [78.9, 89.1] vs 68.0% re-arming by 'stay near last host', 48.0% random re-arming, 3.5% static Stackelberg decoys (which it learned to avoid). k=1: 69.0% vs 63.0% / 24.0% / 1.0%. Random attacker: forecaster = heuristics (~72%), as expected. Caveats: tripwires sit on real hosts (different mechanics from decoys), and the PPO attacker never trained against live defense
- [x] Arms race against live defense (`scripts/run_live_halflife.py`, [summary](results/netsim/live_halflife_summary.md)), 2 seeds, same protocol as the static half-life: a fresh PPO attacker practising 1,920 intrusions does NOT learn to evade forecaster-moved tripwires (caught 68.8% -> 66.7%, attacker wins 6%; half-life not reached). Against tripwires moved by 'stay near last host' it starts learning (65.4% -> 53.7% caught, wins 6.7% -> 34.6%). Static Stackelberg decoys: 33% -> 5% caught, wins 78%. Caveat: with the forecaster the attacker almost never wins, so PPO gets little positive reward to learn from; a stronger attacker (curriculum, longer training, observation of tripwires) is the next test
- [x] Stronger attacker (`scripts/run_live_curriculum.py`, [summary](results/netsim/live_curriculum_summary.md)): curriculum of tripwire firing 0 -> 10 -> 25 -> 50%, 6,144 practice intrusions, 2 seeds. The attacker learns to win more (6% -> 17-19% wins, mostly in the first, undefended stage) but is still caught 77% of the time at the end (69% before training: longer intrusions touch more tripwires). A defender that refits its forecaster after each stage ends at 75.8% caught / 12.1% attacker wins vs 76.7% / 17.5% fixed; the difference is within noise (120 intrusions per seed per point)
- [x] Same arms race, 4 seeds x 480 intrusions per point ([summary](results/netsim/live_curriculum_big_summary.md)): the curriculum attacker ends at 75-79% caught, 11-12% wins (from 68% / 3% untrained). Retraining the forecaster helps a little: +3.4 pts caught (pooled CI +0.7..+6.1) and -1.6 pts attacker wins (CI -3.6..+0.5), but per-seed differences range -3.7..+11.5, so treat it as a small, not yet seed-robust gain. Live defense holds up against every attacker trained so far
- [x] Adaptive-attacker test via 3-round self-play (`scripts/run_selfplay.py`, results in `results/netsim/selfplay_*`). Stackelberg decoys keep catching scripted attackers (47-66%), but the PPO attacker learns to avoid them: basic decoys 0-0.6% caught by round 2 (decoy actions ~10,000x less likely than real); realistic decoys (no tells) 6-8% caught. Deception that only works on attackers who haven't trained against it is the honest headline
- [x] Defender that learns too (`harbinger/netsim/learned_defender.py`, `scripts/run_coevolution.py`): randomized decoy-placement policy trained with REINFORCE, alternating with the PPO attacker. Generation 3 on 15 held-out networks (seed 0): learned defender catches the learned attacker 32.0% vs Stackelberg 14.7% vs random 4.0%, and still catches scripted attackers 47-52% (Stackelberg 58-59%)
- [x] Second seed does NOT replicate: with seed 1 the learned attacker wins the arms race (learned defender catches it 22.7% -> 4.0% -> 0% -> 0% over generations; Stackelberg similar). Across both seeds the learned defender matches or beats Stackelberg against the learned attacker in 7 of 8 generations, but the absolute catch rate against an adapting attacker is unstable
- [x] Fictitious play (`--fictitious`, pools of all past opponents), 2 seeds: the attacker still wins. Learned defender vs learned attacker by generation: seed 0: 34% -> 28% -> 6% -> 0%; seed 1: 26% -> 1% -> 3% -> 11% (Stackelberg: 27% -> 0% and 17% -> 5%). Conclusion so far: in this simulator, an attacker allowed ~1,000 practice attacks per generation against the same kind of network learns to evade any static or learned decoy policy
- [x] Deception half-life (`scripts/run_halflife.py`, 3 seeds, realistic decoys): Stackelberg decoys start at 33% caught and keep half that for 388-816 practice attacks; by 1,920 practice attacks 5% caught and the attacker wins 78%. Random decoys start at 21%. Usable rule: rotate decoy placements well before an attacker could rehearse a few hundred intrusions against them

## H4: scale

- [x] Project list from OSV (`scripts/make_project_list.py`): OSS-Fuzz alone has only 82 GitHub repos with >=10 fix commits, so the GIT (CVE) feed is added: 1,442 repos with >=10 fixes. Shard builder (`scripts/build_shard.py`) keeps repos that are >=50% C/C++ by file tree, deletes clones after use; manual sharded workflow `scale-build.yml`. Smoke test: ffmpeg 596k function-forecasts in 166 s
- [ ] Run scale-build in Actions (needs Srini: minutes budget / public repo decision), then combine shards and backtest at scale
- [x] Incremental caches: commit logs stored with their HEAD and extended with `old..HEAD` (full re-read if history was rewritten); parsed functions cached per blob id; both live under `.cache/`, which the weekly Action restores. fluent-bit log: 0.70 s full, 0.03 s cached
- [x] C++ engine (`engine/engine.cpp`, pybind11 + tree-sitter C API, `engine/build.sh` fetches grammar sources): output identical to the Python parser on 300 sampled real files (0 mismatches). Benchmark, radare2 snapshot (1,897 files, 30.5 MB): Python 8.1 s, engine 6.1 s serial, 2.6 s with 4 threads (engine releases the GIL while parsing). Honest note: after earlier Python optimizations, tree-sitter parsing itself is ~75% of the time, so the engine's gain is modest; real speedups come from the per-blob cache
- [ ] Consider making the repo public for free unlimited Actions minutes (Srini decides)

## Moats (things a prompt cannot reproduce)

Code can be regenerated; these cannot, because they need elapsed time, real-world outcomes, or human judgment.

- [ ] Prospective track record: every weekly forecast sealed and timestamped from Dec 14 on. Proofs cannot be backdated, so each week is a head start nobody can copy
- [-] (merged into North star) Hand-verified root-cause dataset: for each fix, the function where the bug actually was (not just what the patch touched); target 1,000+ labels with a written labeling guide
- [-] (expanded in North star) Forecast-guided fuzzing on free compute: point fuzzers (libFuzzer/AFL++ in Actions) at top-ranked, under-fuzzed functions; report crashes to maintainers through coordinated disclosure. Goal: credited bugs
- [ ] Findings writeup (arXiv-style): prospective accuracy, what predicts security bugs at function level, decoy results under adaptive attackers
- [ ] Trained artifacts from long self-play runs, published with seeds and eval harness

## Phase 4: demo

- [x] Results page v1 (`scripts/build_dashboard.py` -> `site/index.html`): self-contained, inline SVG charts with hover and table views, light/dark, phone width; built only from committed results
- [ ] Web app: forecast map, code-risk view (per-function drill-down), live attack replay, sealed-forecast scoreboard
- [ ] One-command demo mode on recorded data
- [ ] 60-second demo video and LinkedIn launch post

## Not doing (needs paid services)

- Autonomous Claude bug-hunting agent (paid API)
- GPU training on paid cloud
