# Scheduling harnesses: interleaving and feedback

nDPI rows are all on the current rig (requests 37 and 38: same memory settings, no loop count). Little-CMS interleaved rows are request 35 (loop count still on) and its sequential rows request 28, so Little-CMS comparisons are less well matched. The unmatched nDPI comparison reported earlier (interleaved 18/188 vs sequential 9/188, p = 0.012) is withdrawn: on the matched control the sequential splits re-found 14/188 and 13/188.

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
| nDPI | 47 (8) | 18/188 | 14/188 | 7 / 5 | 0.30 | 0.252 | 0.249 |
| Little-CMS | 15 (4) | 13/90 | 14/90 | 3 / 3 | 2.00 | 1.000 | 1.000 |
| **All projects** | 62 (12) | 31/278 | 28/278 | 10 / 8 | 0.56 | 0.520 | 0.521 |

Sources: Little-CMS_ci.csv, nDPI_ci.csv


## afl_pick vs afl_rr: pooled rediscovery comparison

Trials are compared within each known bug (same version, harnesses, seeds and budget), then pooled. Bugs: run by both setups (in brackets: found by at least one trial, the only ones that carry evidence). Odds ratio > 1 means afl_pick re-finds more (Mantel-Haenszel); p values are two-sided (CMH chi-square, and a within-bug permutation test with 20,000 shuffles).

| Project | Bugs | afl_rr finds | afl_pick finds | Distinct bugs found (afl_rr / afl_pick) | Odds ratio | CMH p | Permutation p |
|---|---|---|---|---|---|---|---|
| nDPI | 47 (8) | 18/188 | 13/188 | 7 / 4 | 0.17 | 0.107 | 0.097 |
| Little-CMS | 15 (4) | 13/90 | 16/90 | 3 / 3 | 4.00 | 0.312 | 0.302 |
| **All projects** | 62 (12) | 31/278 | 29/278 | 10 / 7 | 0.71 | 0.752 | 0.750 |

Sources: Little-CMS_ci.csv, nDPI_ci.csv


## afl_all vs afl_adapt: pooled rediscovery comparison

Trials are compared within each known bug (same version, harnesses, seeds and budget), then pooled. Bugs: run by both setups (in brackets: found by at least one trial, the only ones that carry evidence). Odds ratio > 1 means afl_all re-finds more (Mantel-Haenszel); p values are two-sided (CMH chi-square, and a within-bug permutation test with 20,000 shuffles).

| Project | Bugs | afl_adapt finds | afl_all finds | Distinct bugs found (afl_adapt / afl_all) | Odds ratio | CMH p | Permutation p |
|---|---|---|---|---|---|---|---|
| nDPI | 47 (8) | 18/188 | 14/188 | 7 / 5 | 0.41 | 0.306 | 0.305 |
| Little-CMS | 15 (4) | 15/90 | 14/90 | 4 / 3 | 0.77 | 1.000 | 1.000 |
| **All projects** | 62 (12) | 33/278 | 28/278 | 11 / 8 | 0.55 | 0.314 | 0.308 |

Sources: Little-CMS_ci.csv, nDPI_ci.csv


## afl_pick vs afl_adapt: pooled rediscovery comparison

Trials are compared within each known bug (same version, harnesses, seeds and budget), then pooled. Bugs: run by both setups (in brackets: found by at least one trial, the only ones that carry evidence). Odds ratio > 1 means afl_pick re-finds more (Mantel-Haenszel); p values are two-sided (CMH chi-square, and a within-bug permutation test with 20,000 shuffles).

| Project | Bugs | afl_adapt finds | afl_pick finds | Distinct bugs found (afl_adapt / afl_pick) | Odds ratio | CMH p | Permutation p |
|---|---|---|---|---|---|---|---|
| nDPI | 47 (8) | 18/188 | 13/188 | 7 / 4 | 0.29 | 0.154 | 0.147 |
| Little-CMS | 15 (4) | 15/90 | 16/90 | 4 / 3 | 1.27 | 1.000 | 1.000 |
| **All projects** | 62 (12) | 33/278 | 29/278 | 11 / 7 | 0.62 | 0.445 | 0.443 |

Sources: Little-CMS_ci.csv, nDPI_ci.csv

