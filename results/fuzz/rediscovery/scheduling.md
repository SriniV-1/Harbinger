# Scheduling harnesses: interleaving and feedback

All rows are matched: same rig, memory settings and runner image within each project (nDPI requests 37 and 38; Little-CMS request 39, earlier rows in Little-CMS_before_matched.csv). The earlier unmatched nDPI comparison (interleaved 18/188 vs sequential 9/188, p = 0.012) is withdrawn. Seven comparisons are shown, so a single p near 0.04 is not strong evidence on its own (Bonferroni threshold 0.007).

| arm | nDPI | Little-CMS | both | distinct bugs |
|---|---|---|---|---|
| afl_adapt (interleaved, learns) | 18/188 | 16/90 | 34/278 | 11 |
| afl_rr (interleaved, even) | 18/188 | 14/90 | 32/278 | 10 |
| afl_all (sequential, even) | 14/188 | 15/90 | 29/278 | 9 |
| afl_pick (sequential, forecast) | 13/188 | 13/90 | 26/278 | 8 |
| afl_rr_pick (interleaved, forecast) | 14/188 | 10/90 | 24/278 | 9 |

## afl_rr vs afl_adapt: pooled rediscovery comparison

Trials are compared within each known bug (same version, harnesses, seeds and budget), then pooled. Bugs: run by both setups (in brackets: found by at least one trial, the only ones that carry evidence). Odds ratio > 1 means afl_rr re-finds more (Mantel-Haenszel); p values are two-sided (CMH chi-square, and a within-bug permutation test with 20,000 shuffles).

| Project | Bugs | afl_adapt finds | afl_rr finds | Distinct bugs found (afl_adapt / afl_rr) | Odds ratio | CMH p | Permutation p |
|---|---|---|---|---|---|---|---|
| nDPI | 47 (9) | 18/188 | 18/188 | 7 / 7 | 1.00 | 1.000 | 1.000 |
| Little-CMS | 15 (4) | 16/90 | 14/90 | 4 / 3 | 0.57 | 0.692 | 0.689 |
| **All projects** | 62 (13) | 34/278 | 32/278 | 11 / 10 | 0.80 | 0.805 | 0.805 |

Sources: Little-CMS_ci.csv, nDPI_ci.csv


## afl_rr_pick vs afl_adapt: pooled rediscovery comparison

Trials are compared within each known bug (same version, harnesses, seeds and budget), then pooled. Bugs: run by both setups (in brackets: found by at least one trial, the only ones that carry evidence). Odds ratio > 1 means afl_rr_pick re-finds more (Mantel-Haenszel); p values are two-sided (CMH chi-square, and a within-bug permutation test with 20,000 shuffles).

| Project | Bugs | afl_adapt finds | afl_rr_pick finds | Distinct bugs found (afl_adapt / afl_rr_pick) | Odds ratio | CMH p | Permutation p |
|---|---|---|---|---|---|---|---|
| nDPI | 47 (9) | 18/188 | 14/188 | 7 / 7 | 0.52 | 0.392 | 0.387 |
| Little-CMS | 15 (4) | 16/90 | 10/90 | 4 / 2 | 0.10 | 0.047 | 0.041 |
| **All projects** | 62 (13) | 34/278 | 24/278 | 11 / 9 | 0.33 | 0.037 | 0.032 |

Sources: Little-CMS_ci.csv, nDPI_ci.csv


## afl_all vs afl_adapt: pooled rediscovery comparison

Trials are compared within each known bug (same version, harnesses, seeds and budget), then pooled. Bugs: run by both setups (in brackets: found by at least one trial, the only ones that carry evidence). Odds ratio > 1 means afl_all re-finds more (Mantel-Haenszel); p values are two-sided (CMH chi-square, and a within-bug permutation test with 20,000 shuffles).

| Project | Bugs | afl_adapt finds | afl_all finds | Distinct bugs found (afl_adapt / afl_all) | Odds ratio | CMH p | Permutation p |
|---|---|---|---|---|---|---|---|
| nDPI | 47 (8) | 18/188 | 14/188 | 7 / 5 | 0.41 | 0.306 | 0.305 |
| Little-CMS | 15 (4) | 16/90 | 15/90 | 4 / 4 | 0.75 | 1.000 | 1.000 |
| **All projects** | 62 (12) | 34/278 | 29/278 | 11 / 9 | 0.53 | 0.305 | 0.308 |

Sources: Little-CMS_ci.csv, nDPI_ci.csv


## afl_pick vs afl_adapt: pooled rediscovery comparison

Trials are compared within each known bug (same version, harnesses, seeds and budget), then pooled. Bugs: run by both setups (in brackets: found by at least one trial, the only ones that carry evidence). Odds ratio > 1 means afl_pick re-finds more (Mantel-Haenszel); p values are two-sided (CMH chi-square, and a within-bug permutation test with 20,000 shuffles).

| Project | Bugs | afl_adapt finds | afl_pick finds | Distinct bugs found (afl_adapt / afl_pick) | Odds ratio | CMH p | Permutation p |
|---|---|---|---|---|---|---|---|
| nDPI | 47 (8) | 18/188 | 13/188 | 7 / 4 | 0.29 | 0.154 | 0.147 |
| Little-CMS | 15 (5) | 16/90 | 13/90 | 4 / 4 | 0.49 | 0.472 | 0.477 |
| **All projects** | 62 (13) | 34/278 | 26/278 | 11 / 8 | 0.38 | 0.076 | 0.077 |

Sources: Little-CMS_ci.csv, nDPI_ci.csv


## afl_all vs afl_rr: pooled rediscovery comparison

Trials are compared within each known bug (same version, harnesses, seeds and budget), then pooled. Bugs: run by both setups (in brackets: found by at least one trial, the only ones that carry evidence). Odds ratio > 1 means afl_all re-finds more (Mantel-Haenszel); p values are two-sided (CMH chi-square, and a within-bug permutation test with 20,000 shuffles).

| Project | Bugs | afl_rr finds | afl_all finds | Distinct bugs found (afl_rr / afl_all) | Odds ratio | CMH p | Permutation p |
|---|---|---|---|---|---|---|---|
| nDPI | 47 (8) | 18/188 | 14/188 | 7 / 5 | 0.30 | 0.252 | 0.249 |
| Little-CMS | 15 (4) | 14/90 | 15/90 | 3 / 4 | 1.75 | 1.000 | 1.000 |
| **All projects** | 62 (12) | 32/278 | 29/278 | 10 / 9 | 0.58 | 0.542 | 0.542 |

Sources: Little-CMS_ci.csv, nDPI_ci.csv


## afl_pick vs afl_rr: pooled rediscovery comparison

Trials are compared within each known bug (same version, harnesses, seeds and budget), then pooled. Bugs: run by both setups (in brackets: found by at least one trial, the only ones that carry evidence). Odds ratio > 1 means afl_pick re-finds more (Mantel-Haenszel); p values are two-sided (CMH chi-square, and a within-bug permutation test with 20,000 shuffles).

| Project | Bugs | afl_rr finds | afl_pick finds | Distinct bugs found (afl_rr / afl_pick) | Odds ratio | CMH p | Permutation p |
|---|---|---|---|---|---|---|---|
| nDPI | 47 (8) | 18/188 | 13/188 | 7 / 4 | 0.17 | 0.107 | 0.097 |
| Little-CMS | 15 (4) | 14/90 | 13/90 | 3 / 4 | 0.62 | 1.000 | 1.000 |
| **All projects** | 62 (12) | 32/278 | 26/278 | 10 / 8 | 0.31 | 0.125 | 0.122 |

Sources: Little-CMS_ci.csv, nDPI_ci.csv


## afl_all vs afl_pick: pooled rediscovery comparison

Trials are compared within each known bug (same version, harnesses, seeds and budget), then pooled. Bugs: run by both setups (in brackets: found by at least one trial, the only ones that carry evidence). Odds ratio > 1 means afl_all re-finds more (Mantel-Haenszel); p values are two-sided (CMH chi-square, and a within-bug permutation test with 20,000 shuffles).

| Project | Bugs | afl_pick finds | afl_all finds | Distinct bugs found (afl_pick / afl_all) | Odds ratio | CMH p | Permutation p |
|---|---|---|---|---|---|---|---|
| nDPI | 47 (5) | 13/188 | 14/188 | 4 / 5 | 2.33 | 1.000 | 1.000 |
| Little-CMS | 15 (5) | 13/90 | 15/90 | 4 / 4 | 2.20 | 0.669 | 0.670 |
| **All projects** | 62 (10) | 26/278 | 29/278 | 8 / 9 | 2.24 | 0.484 | 0.483 |

Sources: Little-CMS_ci.csv, nDPI_ci.csv

