# Function-level backtest: which functions get the next security fix?

Projects: 24 · evaluation cutoffs: 19 · function-forecasts scored: 2,840,656 · functions that got a security fix: 724

Recall is measured within each project's ranking for each forecast date.

|                                                          |   brier |   avg_precision |   recall_top1pct |   recall_top5pct |   positives |        files |
|:---------------------------------------------------------|--------:|----------------:|-----------------:|-----------------:|------------:|-------------:|
| Harbinger function model                                 |  0.0003 |          0.0073 |           0.1064 |           0.2901 |    724.0000 | 2840656.0000 |
| Hybrid: fixed before first, then model                   |  0.0061 |          0.0058 |           0.1036 |           0.2887 |    724.0000 | 2840656.0000 |
| Hybrid per line: fixed before first, then model per line |  0.0060 |          0.0040 |           0.0691 |           0.2099 |    724.0000 | 2840656.0000 |
| Baseline: function fix history                           |  0.0004 |          0.0026 |           0.1008 |           0.1809 |    724.0000 | 2840656.0000 |
| Baseline: file fix history                               |  0.0004 |          0.0015 |           0.0331 |           0.1340 |    724.0000 | 2840656.0000 |
| Baseline: file churn                                     |  0.0003 |          0.0005 |           0.0262 |           0.1340 |    724.0000 | 2840656.0000 |
| Baseline: function size (LOC)                            |  0.0003 |          0.0015 |           0.0967 |           0.2845 |    724.0000 | 2840656.0000 |
| Baseline: cyclomatic complexity                          |  0.0003 |          0.0012 |           0.0939 |           0.2680 |    724.0000 | 2840656.0000 |
| Baseline: fix history, then size                         |  0.0004 |          0.0027 |           0.1271 |           0.2942 |    724.0000 | 2840656.0000 |

## Is the lead real? (cluster bootstrap over project-quarters, 2,000 resamples)

| model                                  | vs                               | top   |   recall diff | 95% CI           |   P(model better) |
|:---------------------------------------|:---------------------------------|:------|--------------:|:-----------------|------------------:|
| Harbinger function model               | Baseline: function fix history   | 1%    |        +0.006 | [-0.034, +0.044] |            +0.586 |
| Harbinger function model               | Baseline: function fix history   | 5%    |        +0.109 | [+0.060, +0.162] |            +1.000 |
| Harbinger function model               | Baseline: file fix history       | 1%    |        +0.073 | [+0.033, +0.113] |            +0.999 |
| Harbinger function model               | Baseline: file fix history       | 5%    |        +0.156 | [+0.097, +0.213] |            +1.000 |
| Harbinger function model               | Baseline: file churn             | 1%    |        +0.080 | [+0.052, +0.113] |            +1.000 |
| Harbinger function model               | Baseline: file churn             | 5%    |        +0.156 | [+0.088, +0.219] |            +1.000 |
| Harbinger function model               | Baseline: function size (LOC)    | 1%    |        +0.010 | [-0.024, +0.045] |            +0.692 |
| Harbinger function model               | Baseline: function size (LOC)    | 5%    |        +0.006 | [-0.045, +0.063] |            +0.581 |
| Harbinger function model               | Baseline: cyclomatic complexity  | 1%    |        +0.012 | [-0.017, +0.048] |            +0.751 |
| Harbinger function model               | Baseline: cyclomatic complexity  | 5%    |        +0.022 | [-0.027, +0.075] |            +0.809 |
| Harbinger function model               | Baseline: fix history, then size | 1%    |        -0.021 | [-0.060, +0.016] |            +0.122 |
| Harbinger function model               | Baseline: fix history, then size | 5%    |        -0.004 | [-0.060, +0.052] |            +0.424 |
| Hybrid: fixed before first, then model | Baseline: fix history, then size | 1%    |        -0.023 | [-0.053, +0.004] |            +0.042 |
| Hybrid: fixed before first, then model | Baseline: fix history, then size | 5%    |        -0.006 | [-0.054, +0.046] |            +0.398 |
| Hybrid: fixed before first, then model | Harbinger function model         | 1%    |        -0.003 | [-0.027, +0.019] |            +0.392 |
| Hybrid: fixed before first, then model | Harbinger function model         | 5%    |        -0.001 | [-0.036, +0.036] |            +0.447 |

## Effort-aware: share of fixed functions found after reading X% of the code

A reviewer reads functions in ranked order until a budget of lines is spent. Ranking big functions first is no longer free. 'per line' variants rank by forecast divided by function length.

|                                                          |   recall @ 1% of lines |   recall @ 5% of lines |   recall @ 20% of lines |
|:---------------------------------------------------------|-----------------------:|-----------------------:|------------------------:|
| Harbinger function model                                 |                  0.017 |                  0.077 |                   0.269 |
| Hybrid: fixed before first, then model                   |                  0.023 |                  0.098 |                   0.308 |
| Hybrid per line: fixed before first, then model per line |                  0.028 |                  0.116 |                   0.329 |
| Baseline: function fix history                           |                  0.029 |                  0.108 |                   0.271 |
| Baseline: file fix history                               |                  0.018 |                  0.086 |                   0.329 |
| Baseline: file churn                                     |                  0.023 |                  0.093 |                   0.329 |
| Baseline: function size (LOC)                            |                  0.003 |                  0.021 |                   0.145 |
| Baseline: cyclomatic complexity                          |                  0.003 |                  0.019 |                   0.144 |
| Baseline: fix history, then size                         |                  0.022 |                  0.102 |                   0.246 |
| Harbinger per line                                       |                  0.028 |                  0.108 |                   0.341 |
| Fix history per line                                     |                  0.023 |                  0.086 |                   0.253 |

| model                                                    | vs                               | lines read   |   recall diff | 95% CI           |   P(model better) |
|:---------------------------------------------------------|:---------------------------------|:-------------|--------------:|:-----------------|------------------:|
| Harbinger function model                                 | Baseline: function fix history   | 5%           |        -0.030 | [-0.068, +0.009] |            +0.059 |
| Harbinger function model                                 | Baseline: function fix history   | 20%          |        -0.001 | [-0.053, +0.057] |            +0.465 |
| Harbinger function model                                 | Fix history per line             | 5%           |        -0.008 | [-0.056, +0.044] |            +0.347 |
| Harbinger function model                                 | Fix history per line             | 20%          |        +0.017 | [-0.057, +0.094] |            +0.663 |
| Harbinger function model                                 | Baseline: fix history, then size | 5%           |        -0.025 | [-0.064, +0.015] |            +0.102 |
| Harbinger function model                                 | Baseline: fix history, then size | 20%          |        +0.023 | [-0.029, +0.082] |            +0.786 |
| Harbinger function model                                 | Baseline: function size (LOC)    | 5%           |        +0.057 | [+0.023, +0.097] |            +1.000 |
| Harbinger function model                                 | Baseline: function size (LOC)    | 20%          |        +0.124 | [+0.074, +0.178] |            +1.000 |
| Harbinger per line                                       | Baseline: function fix history   | 5%           |        +0.000 | [-0.039, +0.041] |            +0.488 |
| Harbinger per line                                       | Baseline: function fix history   | 20%          |        +0.070 | [+0.001, +0.147] |            +0.976 |
| Harbinger per line                                       | Fix history per line             | 5%           |        +0.022 | [-0.025, +0.073] |            +0.820 |
| Harbinger per line                                       | Fix history per line             | 20%          |        +0.088 | [+0.002, +0.174] |            +0.978 |
| Harbinger per line                                       | Baseline: fix history, then size | 5%           |        +0.006 | [-0.035, +0.047] |            +0.592 |
| Harbinger per line                                       | Baseline: fix history, then size | 20%          |        +0.095 | [+0.024, +0.177] |            +0.997 |
| Harbinger per line                                       | Baseline: function size (LOC)    | 5%           |        +0.087 | [+0.049, +0.132] |            +1.000 |
| Harbinger per line                                       | Baseline: function size (LOC)    | 20%          |        +0.196 | [+0.120, +0.277] |            +1.000 |
| Hybrid per line: fixed before first, then model per line | Baseline: function fix history   | 5%           |        +0.008 | [-0.022, +0.042] |            +0.679 |
| Hybrid per line: fixed before first, then model per line | Baseline: function fix history   | 20%          |        +0.058 | [+0.005, +0.117] |            +0.986 |
| Hybrid per line: fixed before first, then model per line | Fix history per line             | 5%           |        +0.030 | [-0.012, +0.078] |            +0.905 |
| Hybrid per line: fixed before first, then model per line | Fix history per line             | 20%          |        +0.076 | [-0.003, +0.155] |            +0.969 |
| Hybrid per line: fixed before first, then model per line | Baseline: fix history, then size | 5%           |        +0.014 | [-0.019, +0.049] |            +0.777 |
| Hybrid per line: fixed before first, then model per line | Baseline: fix history, then size | 20%          |        +0.083 | [+0.028, +0.148] |            +0.998 |
| Hybrid per line: fixed before first, then model per line | Baseline: function size (LOC)    | 5%           |        +0.095 | [+0.053, +0.142] |            +1.000 |
| Hybrid per line: fixed before first, then model per line | Baseline: function size (LOC)    | 20%          |        +0.184 | [+0.112, +0.264] |            +1.000 |

## Most important features (share of gain)

|                       |   share |
|:----------------------|--------:|
| f_proj_files          |   0.109 |
| pct_fn_loc            |   0.071 |
| f_proj_commits_365    |   0.062 |
| f_age_days            |   0.042 |
| f_sec_decay           |   0.042 |
| f_dir_sec_decay       |   0.039 |
| f_days_since_last     |   0.033 |
| fns_in_file           |   0.032 |
| f_pct_days_since_last |   0.032 |
| loc                   |   0.028 |
| f_pct_sec_decay       |   0.027 |
| f_dir_commits_365     |   0.027 |
| f_proj_sec_365        |   0.026 |
| f_pct_dir_commits_365 |   0.025 |
| f_pct_n_commits_all   |   0.023 |
