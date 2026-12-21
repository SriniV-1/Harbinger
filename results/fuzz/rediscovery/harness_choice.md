# afl_pick vs afl_all: pooled rediscovery comparison

Trials are compared within each known bug (same version, harnesses, seeds and budget), then pooled. Bugs: run by both setups (in brackets: found by at least one trial, the only ones that carry evidence). Odds ratio > 1 means afl_pick re-finds more (Mantel-Haenszel); p values are two-sided (CMH chi-square, and a within-bug permutation test with 20,000 shuffles).

| Project | Bugs | afl_all finds | afl_pick finds | Distinct bugs found (afl_all / afl_pick) | Odds ratio | CMH p | Permutation p |
|---|---|---|---|---|---|---|---|
| Little-CMS | 15 (4) | 22/135 | 26/135 | 4 / 4 | 2.29 | 0.337 | 0.329 |
| QuickJS | 10 (1) | 3/60 | 4/60 | 1 / 1 | 2.00 | 1.000 | 1.000 |
| nDPI | 47 (5) | 9/188 | 11/188 | 4 / 4 | 1.67 | 0.708 | 0.709 |
| **All projects** | 72 (10) | 34/383 | 41/383 | 9 / 9 | 1.98 | 0.181 | 0.178 |

Sources: Little-CMS_pick_round1.csv, Little-CMS_pick_round2.csv, nDPI_ci.csv, quickjs_ci.csv
