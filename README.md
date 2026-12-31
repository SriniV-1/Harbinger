# Harbinger

Harbinger forecasts where an attacker will strike next and acts before they arrive. It produces a calibrated probability for each crown-jewel asset (the chance an attacker reaches it, by which route, and how soon), updated at three horizons:

| Horizon | Question | Status |
| --- | --- | --- |
| Months (code) | Which files will hold the next security bug? | **Backtest working** |
| Days (network) | Which routes would an attacker take through this network? | Planned |
| Minutes (live) | What is the attacker's next move, and where should decoys go? | Planned |

## First result: forecasting the next security fix

A walk-forward backtest on 24 open-source C/C++ projects (OSS-Fuzz security bugs from [OSV.dev](https://osv.dev)). At each quarterly cutoff from 2022 to mid-2026, the model trains only on information available before the cutoff and forecasts which files will receive a security fix in the next 90 days.

| Model | Average precision | Recall in top 1% of files | Recall in top 5% |
| --- | --- | --- | --- |
| Harbinger model | **0.058** | 15.5% | 39.4% |
| Experimental: LambdaRank + isotonic | 0.029 | **16.2%** | **40.1%** |
| Baseline: past fix count | 0.036 | 16.0% | 33.2% |
| Baseline: recent churn | 0.023 | 16.0% | 38.6% |

Recall is measured within each project's ranking for each forecast date, with tied scores broken at random. 248,960 file-forecasts, 464 files that actually received a security fix. Candidate files are limited to languages that have had a security fix in that project, and bulk fix commits (more than 20 files, such as vendored-library bumps) are dropped from labels. The model's lowest-risk 20% of files received zero security fixes across all 19 forecasts. Full report with calibration plot and per-project breakdown: [results/backtest_summary.md](results/backtest_summary.md).

### Function level

The same question asked per function (24 projects, 19 quarters, 2.84M function-forecasts, 724 functions that received a security fix), using a tree-sitter C/C++ parser, call graphs, fuzz-harness reachability and neighbor features:

| Model | Recall in top 1% of functions | Recall in top 5% |
| --- | --- | --- |
| Harbinger function model (LightGBM + call-graph neighbor features) | 10.4% | **29.8%** |
| Baseline: fix history, then function size | **12.7%** | 29.4% |
| Baseline: function size (LOC) | 9.7% | 28.5% |
| Baseline: function fix history alone | 10.1% | 18.1% |
| Baseline: file fix history | 3.3% | 13.4% |
| Call-graph GNN (v1) | 8.8% | 24.7% |

95% intervals from a cluster bootstrap over project-quarters are in [results/functions/summary_propagated.md](results/functions/summary_propagated.md). The model clearly beats history-only and file-level rankings; it is statistically tied with the strong "previously fixed, then biggest" heuristic. The GNN did not beat gradient-boosted trees, and an ablation shows the call-graph and fuzz-reachability features add nothing measurable yet (removing them moves recall by under 1 point, [ablation.md](results/functions/ablation.md)).

Top-k recall lets a ranker take big functions for free, so we also charge for every line read. Ranked by forecast per line, Harbinger finds 34.3% of fixed functions after reading 20% of each project's code. The hybrid (previously fixed functions first, then the model per line) finds **35.9%**, vs 24.6% for "fix history, then size" (+11.3 pts, 95% CI +5.3 to +18.0); at 5% of lines the two tie.

### Where will fuzzers crash next?

In the [saved retrospective evaluation](results/functions/crash_summary.md), the crash-trained model recalled **32.7%** of positive cases in the top 1% of functions. The patch-trained model recalled 13.6% and the fix-history-then-size baseline recalled 12.9% on the same labels. The difference against the patch-trained model was **+19.1 percentage points** (95% CI +14.4 to +24.1).

The test counted 920 positives among 2,840,686 function-forecasts across 19 quarters. A positive was a function in the first three crash frames of an OSS-Fuzz vulnerability fixed within the next 90 days. The [results index](results/README.md) explains the earlier 27.4% figure, the limits of the comparison and the separate prospective ledger.

### Network level: attacker vs defender self-play

A seeded enterprise-network simulator (DMZ, workstations, servers, domain controllers; exploitable services, admin rights, cached credentials) with scripted attackers (including a BloodHound-style planner), a PPO-trained attacker, and decoy defenders. Results in [results/netsim/](results/netsim/):

- Against scripted attackers, game-theoretic (Stackelberg) decoy placement works: 5 decoys catch 73.9% of attacks vs 12.9% for random placement.
- A learning attacker breaks it: it learns to spot decoys (decoy actions become ~10,000x less likely than real ones) and finds a route around the domain controller. Removing the tells helps (0% to 6-8% caught).
- A learning, randomized defender helps early in co-evolution but an attacker with ~1,000 practice runs wins the arms race in 3 of 4 runs.
- **Deception half-life**: decoys keep half their catch rate for roughly 400-800 practice attacks, which gives defenders a concrete rotation budget.

The lead over the churn baseline is small at the top of the ranking, and the feature set was chosen on these same cutoffs. The [prospective ledger](app/data/ledger.json) records a separate file-level test. Its four December 2026 entries have March 2027 window ends and no scores in this snapshot.

## Try it: the Time Machine

`python -m http.server 8000 -d app`, then open http://localhost:8000. Pick any of 19 quarterly dates from 2022 to 2026,
press **Reveal the future**, and every function that crashed under a fuzzer or got a security fix in the next 90 days
lands at the rank Harbinger gave it beforehand. Across all dates, Harbinger's top 1% held 19.3% of the 1,506
functions that broke, vs 12.2% for the best simple baseline and 0.7% by chance.

## Sealed weekly forecasts

Every Monday a GitHub Action ranks every file in every project, writes `forecasts/<date>/`, and seals it:
SHA-256 hashes of each file go into `manifest.json`, and an [OpenTimestamps](https://opentimestamps.org)
proof anchors that manifest in Bitcoin, so anyone can check the forecast existed on that date and was
never edited (`ots verify forecasts/<date>/manifest.json.ots`). Once a 90-day window (plus a 30-day grace
period for disclosures) closes, `scripts/score_forecasts.py` scores it and updates
[forecasts/SCOREBOARD.md](forecasts/SCOREBOARD.md).

## How it avoids cheating

- Features at cutoff T use only commits dated before T, and only security fixes whose OSV record was **published** before T.
- A training cutoff is used only if its 90-day label window closed before the evaluation cutoff.
- `tests/test_leakage.py` checks both rules.

## Run it

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
pytest -q
python scripts/run_backtest.py   # clones 24 repos (blobless), about 2 minutes
python scripts/make_forecast.py  # this week's sealed forecast
python scripts/score_forecasts.py
```

## Layout

```
harbinger/data/osv.py           OSV bulk export -> security fix commits
harbinger/data/git_history.py   blobless clones -> which files each commit touched
harbinger/forecast/features.py  file-level features at a cutoff (no future data)
harbinger/forecast/backtest.py  walk-forward training and baselines
harbinger/forecast/metrics.py   Brier score, average precision, top-k recall, calibration
configs/projects.yaml           projects, cutoffs, horizon
```
