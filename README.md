# Foresight

Foresight forecasts where an attacker will strike next and acts before they arrive. It produces a calibrated probability for each crown-jewel asset (the chance an attacker reaches it, by which route, and how soon), updated at three horizons:

| Horizon | Question | Status |
| --- | --- | --- |
| Months (code) | Which files will hold the next security bug? | **Backtest working** |
| Days (network) | Which routes would an attacker take through this network? | Planned |
| Minutes (live) | What is the attacker's next move, and where should decoys go? | Planned |

## First result: forecasting the next security fix

A walk-forward backtest on 24 open-source C/C++ projects (OSS-Fuzz security bugs from [OSV.dev](https://osv.dev)). At each quarterly cutoff from 2022 to mid-2026, the model trains only on information available before the cutoff and forecasts which files will receive a security fix in the next 90 days.

| Model | Average precision | Recall in top 1% of files | Recall in top 5% |
| --- | --- | --- | --- |
| Foresight model | **0.058** | 15.5% | 39.4% |
| Experimental: LambdaRank + isotonic | 0.029 | **16.2%** | **40.1%** |
| Baseline: past fix count | 0.036 | 14.4% | 33.8% |
| Baseline: recent churn | 0.023 | **16.2%** | 38.4% |

Recall is measured within each project's ranking for each forecast date. 248,960 file-forecasts, 464 files that actually received a security fix. Candidate files are limited to languages that have had a security fix in that project, and bulk fix commits (more than 20 files, such as vendored-library bumps) are dropped from labels. The model's lowest-risk 20% of files received zero security fixes across all 19 forecasts. Full report with calibration plot and per-project breakdown: [results/backtest_summary.md](results/backtest_summary.md).

These numbers are an honest first pass, not a victory lap: the model's lead over the churn baseline is small at the top of the ranking, and the feature set was chosen on these same cutoffs. The real test is the sealed weekly forecasts (starting December 21, 2026), published with timestamped hashes and scored as fixes land.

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
foresight/data/osv.py           OSV bulk export -> security fix commits
foresight/data/git_history.py   blobless clones -> which files each commit touched
foresight/forecast/features.py  file-level features at a cutoff (no future data)
foresight/forecast/backtest.py  walk-forward training and baselines
foresight/forecast/metrics.py   Brier score, average precision, top-k recall, calibration
configs/projects.yaml           projects, cutoffs, horizon
```
