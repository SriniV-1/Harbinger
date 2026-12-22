# Crash-site model: tuning study (Dec 22, 2026)

Same walk-forward backtest as `crash_summary.md` (19 test quarters 2022-01..2026-07, 920 crash-site
positives in 2.84M function-forecasts). Every variant was run with 3 training seeds (seed = negative
sample + tree seed) unless marked; numbers are means over seeds. Diffs are paired: hits per
project-quarter averaged over seeds, 95% cluster-bootstrap CI over project-quarters, W/L = project-quarters
where the variant finds more / fewer crash sites.

Seed noise matters: the old single model scores 26.4% / 28.9% / 27.7% at top 1% for seeds 0/1/2 (the
published 27.4% was one draw), and a paired bootstrap over project-quarters does not see this, so
comparisons between single runs overstate significance.

| variant | top 1% | top 5% | AP | vs | diff top 1% [CI] | diff top 5% [CI] |
|:--|--:|--:|--:|:--|:--|:--|
| old model (3 seeds) | 0.277 | 0.510 | 0.035 | | | |
| + crash history features | **0.318** | 0.530 | 0.039 | old | **+0.041 [+0.026, +0.059]** 60/25 | **+0.020 [+0.005, +0.038]** |
| + crash history + per-project ranks | 0.313 | 0.530 | 0.037 | old | +0.037 [+0.021, +0.053] | +0.020 [+0.002, +0.038] |
| per-project rank features (10 extra pct ranks) | 0.268 | 0.522 | 0.034 | old | -0.008 [-0.021, +0.004] | +0.012 [-0.003, +0.025] |
| monotone constraints on history features | 0.280 | 0.514 | 0.035 | old | +0.004 [-0.005, +0.013] | +0.004 [-0.007, +0.016] |
| negatives 20% (was 10%) | 0.283 | 0.512 | 0.036 | old | +0.006 [-0.005, +0.017] | +0.002 [-0.009, +0.013] |
| negatives 5% | 0.268 | 0.514 | 0.033 | old | -0.008 [-0.019, +0.003] | +0.004 [-0.007, +0.016] |
| positives weighted x5 | 0.273 | 0.519 | 0.032 | old | -0.004 [-0.014, +0.007] | +0.009 [-0.002, +0.020] |
| LambdaRank per project-quarter | 0.280 | 0.530 | 0.027 | old | +0.004 [-0.014, +0.022] | +0.020 [+0.000, +0.039] |
| hyperparameters by inner validation (1 seed) | 0.277 | 0.515 | 0.032 | old | +0.000 [-0.015, +0.016] | +0.005 [-0.011, +0.023] |
| 5-seed ensemble (1 run) | 0.280 | 0.534 | 0.040 | old | +0.004 [-0.010, +0.017] | **+0.024 [+0.012, +0.038]** |
| crash history + monotone | 0.318 | 0.517 | 0.036 | crash hist | +0.000 [-0.010, +0.010] | -0.013 [-0.025, -0.002] |
| crash history + LambdaRank | 0.337 | 0.565 | 0.036 | crash hist | +0.019 [+0.004, +0.035] | +0.035 [+0.019, +0.053] |
| crash history + inner-validation tuning (1 seed) | 0.315 | 0.534 | 0.041 | crash hist | -0.003 [-0.018, +0.012] | +0.004 [-0.012, +0.020] |
| crash history + 5-seed ensemble (1 run) | 0.327 | 0.550 | 0.046 | crash hist | +0.009 [-0.004, +0.023] | **+0.020 [+0.007, +0.035]** |

Crash history features (`harbinger/forecast/crash_history.py`): past OSS-Fuzz vulnerabilities whose top-3
crash frames name the function (by short name, as the labels match), counted only once the fix was
committed and the OSV record published before the cutoff; plus a 180-day decayed count, days since the
latest, and how many functions in the same file were past crash frames. Gains hold in both halves of the
period (top 1%: 2022-23 0.265 -> 0.303, 2024-26 0.300 -> 0.347) and per line (20% of lines: 0.626 -> 0.646).
Inner validation (grid of 5 settings scored on the last 2 closed training quarters, before each test
quarter) picked non-default settings in most quarters and gained nothing.

Adopted: crash history features and the 5-seed ensemble, now the defaults of
`scripts/run_crash_backtest.py` (`--no-crash-history --seeds 1` gives the old model). LambdaRank is
opt-in (`--ranker`, column `p_crash_rank`): its score is not a probability, so it cannot feed the
per-line ranking, and against the ensemble its top-1% edge disappears (full rebuild: +0.004
[-0.016, +0.024] at top 1%, +0.023 [+0.002, +0.044] at top 5%). Caveat: 14 variants were compared on the
same test quarters; the crash-history gain is large and consistent across seeds and periods, the
ensemble and ranker gains are small and should be rechecked on the 2026-10 quarter once its window closes.
