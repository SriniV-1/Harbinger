# Scheduling harnesses: interleaving and feedback

Post-fix runs (requests 35 and 37): paused-campaign pool, live discovery counts, bounded ASan memory, no loop count. The sequential splits (afl_all, afl_pick) are from earlier runs on the same benchmark (requests 25-28), before the ASan memory limits, so those rows differ in more than scheduling.

## afl_rr vs afl_adapt: pooled rediscovery comparison

Trials are compared within each known bug (same version, harnesses, seeds and budget), then pooled. Bugs: run by both setups (in brackets: found by at least one trial, the only ones that carry evidence). Odds ratio > 1 means afl_rr re-finds more (Mantel-Haenszel); p values are two-sided (CMH chi-square, and a within-bug permutation test with 20,000 shuffles).

| Project | Bugs | afl_adapt finds | afl_rr finds | Distinct bugs found (afl_adapt / afl_rr) | Odds ratio | CMH p | Permutation p |
|---|---|---|---|---|---|---|---|
| nDPI | 47 (9) | 18/188 | 18/188 | 7 / 7 | 1.00 | 1.000 | 1.000 |
| Little-CMS | 15 (5) | 15/90 | 13/90 | 4 / 3 | 0.60 | 0.707 | 0.708 |
| **All projects** | 62 (14) | 33/278 | 31/278 | 11 / 10 | 0.80 | 0.809 | 0.809 |

Sources: Little-CMS_ci.csv, nDPI_ci.csv


## afl_rr_pick vs afl_adapt: pooled rediscovery comparison

Trials are compared within each known bug (same version, harnesses, seeds and budget), then pooled. Bugs: run by both setups (in brackets: found by at least one trial, the only ones that carry evidence). Odds ratio > 1 means afl_rr_pick re-finds more (Mantel-Haenszel); p values are two-sided (CMH chi-square, and a within-bug permutation test with 20,000 shuffles).

| Project | Bugs | afl_adapt finds | afl_rr_pick finds | Distinct bugs found (afl_adapt / afl_rr_pick) | Odds ratio | CMH p | Permutation p |
|---|---|---|---|---|---|---|---|
| nDPI | 47 (9) | 18/188 | 14/188 | 7 / 7 | 0.52 | 0.392 | 0.387 |
| Little-CMS | 15 (4) | 15/90 | 10/90 | 4 / 3 | 0.23 | 0.155 | 0.145 |
| **All projects** | 62 (13) | 33/278 | 24/278 | 11 / 10 | 0.39 | 0.075 | 0.072 |

Sources: Little-CMS_ci.csv, nDPI_ci.csv


## afl_all vs afl_rr: pooled rediscovery comparison

Trials are compared within each known bug (same version, harnesses, seeds and budget), then pooled. Bugs: run by both setups (in brackets: found by at least one trial, the only ones that carry evidence). Odds ratio > 1 means afl_all re-finds more (Mantel-Haenszel); p values are two-sided (CMH chi-square, and a within-bug permutation test with 20,000 shuffles).

| Project | Bugs | afl_rr finds | afl_all finds | Distinct bugs found (afl_rr / afl_all) | Odds ratio | CMH p | Permutation p |
|---|---|---|---|---|---|---|---|
| nDPI | 47 (7) | 18/188 | 9/188 | 7 / 4 | 0.14 | 0.012 | 0.009 |
| Little-CMS | 15 (4) | 13/90 | 14/90 | 3 / 3 | 2.00 | 1.000 | 1.000 |
| **All projects** | 62 (11) | 31/278 | 23/278 | 10 / 7 | 0.30 | 0.052 | 0.050 |

Sources: Little-CMS_ci.csv, nDPI_ci.csv


## afl_pick vs afl_rr: pooled rediscovery comparison

Trials are compared within each known bug (same version, harnesses, seeds and budget), then pooled. Bugs: run by both setups (in brackets: found by at least one trial, the only ones that carry evidence). Odds ratio > 1 means afl_pick re-finds more (Mantel-Haenszel); p values are two-sided (CMH chi-square, and a within-bug permutation test with 20,000 shuffles).

| Project | Bugs | afl_rr finds | afl_pick finds | Distinct bugs found (afl_rr / afl_pick) | Odds ratio | CMH p | Permutation p |
|---|---|---|---|---|---|---|---|
| nDPI | 47 (8) | 18/188 | 11/188 | 7 / 4 | 0.12 | 0.032 | 0.026 |
| Little-CMS | 15 (4) | 13/90 | 16/90 | 3 / 3 | 4.00 | 0.312 | 0.302 |
| **All projects** | 62 (12) | 31/278 | 27/278 | 10 / 7 | 0.56 | 0.382 | 0.375 |

Sources: Little-CMS_ci.csv, nDPI_ci.csv


## afl_all vs afl_adapt: pooled rediscovery comparison

Trials are compared within each known bug (same version, harnesses, seeds and budget), then pooled. Bugs: run by both setups (in brackets: found by at least one trial, the only ones that carry evidence). Odds ratio > 1 means afl_all re-finds more (Mantel-Haenszel); p values are two-sided (CMH chi-square, and a within-bug permutation test with 20,000 shuffles).

| Project | Bugs | afl_adapt finds | afl_all finds | Distinct bugs found (afl_adapt / afl_all) | Odds ratio | CMH p | Permutation p |
|---|---|---|---|---|---|---|---|
| nDPI | 47 (7) | 18/188 | 9/188 | 7 / 4 | 0.18 | 0.017 | 0.015 |
| Little-CMS | 15 (4) | 15/90 | 14/90 | 4 / 3 | 0.77 | 1.000 | 1.000 |
| **All projects** | 62 (11) | 33/278 | 23/278 | 11 / 7 | 0.35 | 0.036 | 0.033 |

Sources: Little-CMS_ci.csv, nDPI_ci.csv

