# Function-level backtest: which functions get the next security fix?

Projects: 24 · evaluation cutoffs: 19 · function-forecasts scored: 2,840,656 · functions that got a security fix: 724

Recall is measured within each project's ranking for each forecast date.

|                                                          |   brier |   avg_precision |   recall_top1pct |   recall_top5pct |   positives |        files |
|:---------------------------------------------------------|--------:|----------------:|-----------------:|-----------------:|------------:|-------------:|
| Foresight function model                                 |  0.0003 |          0.0069 |           0.1036 |           0.2914 |    724.0000 | 2840656.0000 |
| Hybrid: fixed before first, then model                   |  0.0061 |          0.0054 |           0.1064 |           0.3080 |    724.0000 | 2840656.0000 |
| Hybrid per line: fixed before first, then model per line |  0.0060 |          0.0033 |           0.0622 |           0.2155 |    724.0000 | 2840656.0000 |
| Baseline: function fix history                           |  0.0004 |          0.0026 |           0.1008 |           0.1809 |    724.0000 | 2840656.0000 |
| Baseline: file fix history                               |  0.0004 |          0.0015 |           0.0331 |           0.1340 |    724.0000 | 2840656.0000 |
| Baseline: file churn                                     |  0.0003 |          0.0005 |           0.0262 |           0.1340 |    724.0000 | 2840656.0000 |
| Baseline: function size (LOC)                            |  0.0003 |          0.0015 |           0.0967 |           0.2845 |    724.0000 | 2840656.0000 |
| Baseline: cyclomatic complexity                          |  0.0003 |          0.0012 |           0.0939 |           0.2680 |    724.0000 | 2840656.0000 |
| Baseline: fix history, then size                         |  0.0004 |          0.0027 |           0.1271 |           0.2942 |    724.0000 | 2840656.0000 |

## Is the lead real? (cluster bootstrap over project-quarters, 2,000 resamples)

| model                                  | vs                               | top   |   recall diff | 95% CI           |   P(model better) |
|:---------------------------------------|:---------------------------------|:------|--------------:|:-----------------|------------------:|
| Foresight function model               | Baseline: function fix history   | 1%    |        +0.003 | [-0.034, +0.036] |            +0.550 |
| Foresight function model               | Baseline: function fix history   | 5%    |        +0.110 | [+0.057, +0.169] |            +1.000 |
| Foresight function model               | Baseline: file fix history       | 1%    |        +0.070 | [+0.029, +0.110] |            +0.999 |
| Foresight function model               | Baseline: file fix history       | 5%    |        +0.157 | [+0.098, +0.217] |            +1.000 |
| Foresight function model               | Baseline: file churn             | 1%    |        +0.077 | [+0.048, +0.112] |            +1.000 |
| Foresight function model               | Baseline: file churn             | 5%    |        +0.157 | [+0.085, +0.228] |            +1.000 |
| Foresight function model               | Baseline: function size (LOC)    | 1%    |        +0.007 | [-0.024, +0.036] |            +0.659 |
| Foresight function model               | Baseline: function size (LOC)    | 5%    |        +0.007 | [-0.048, +0.067] |            +0.602 |
| Foresight function model               | Baseline: cyclomatic complexity  | 1%    |        +0.010 | [-0.017, +0.038] |            +0.722 |
| Foresight function model               | Baseline: cyclomatic complexity  | 5%    |        +0.023 | [-0.026, +0.077] |            +0.825 |
| Foresight function model               | Baseline: fix history, then size | 1%    |        -0.023 | [-0.060, +0.006] |            +0.057 |
| Foresight function model               | Baseline: fix history, then size | 5%    |        -0.003 | [-0.057, +0.056] |            +0.454 |
| Hybrid: fixed before first, then model | Baseline: fix history, then size | 1%    |        -0.021 | [-0.047, +0.003] |            +0.038 |
| Hybrid: fixed before first, then model | Baseline: fix history, then size | 5%    |        +0.014 | [-0.039, +0.070] |            +0.686 |
| Hybrid: fixed before first, then model | Foresight function model         | 1%    |        +0.003 | [-0.018, +0.026] |            +0.567 |
| Hybrid: fixed before first, then model | Foresight function model         | 5%    |        +0.017 | [-0.020, +0.058] |            +0.780 |

## Effort-aware: share of fixed functions found after reading X% of the code

A reviewer reads functions in ranked order until a budget of lines is spent. Ranking big functions first is no longer free. 'per line' variants rank by forecast divided by function length.

|                                                          |   recall @ 1% of lines |   recall @ 5% of lines |   recall @ 20% of lines |
|:---------------------------------------------------------|-----------------------:|-----------------------:|------------------------:|
| Foresight function model                                 |                  0.026 |                  0.083 |                   0.276 |
| Hybrid: fixed before first, then model                   |                  0.030 |                  0.094 |                   0.318 |
| Hybrid per line: fixed before first, then model per line |                  0.032 |                  0.115 |                   0.348 |
| Baseline: function fix history                           |                  0.029 |                  0.108 |                   0.271 |
| Baseline: file fix history                               |                  0.018 |                  0.086 |                   0.329 |
| Baseline: file churn                                     |                  0.023 |                  0.093 |                   0.329 |
| Baseline: function size (LOC)                            |                  0.003 |                  0.021 |                   0.145 |
| Baseline: cyclomatic complexity                          |                  0.003 |                  0.019 |                   0.144 |
| Baseline: fix history, then size                         |                  0.022 |                  0.102 |                   0.246 |
| Foresight per line                                       |                  0.030 |                  0.112 |                   0.349 |
| Fix history per line                                     |                  0.023 |                  0.086 |                   0.253 |

| model                                                    | vs                               | lines read   |   recall diff | 95% CI           |   P(model better) |
|:---------------------------------------------------------|:---------------------------------|:-------------|--------------:|:-----------------|------------------:|
| Foresight function model                                 | Baseline: function fix history   | 5%           |        -0.025 | [-0.058, +0.009] |            +0.066 |
| Foresight function model                                 | Baseline: function fix history   | 20%          |        +0.006 | [-0.055, +0.072] |            +0.563 |
| Foresight function model                                 | Fix history per line             | 5%           |        -0.003 | [-0.047, +0.044] |            +0.443 |
| Foresight function model                                 | Fix history per line             | 20%          |        +0.023 | [-0.051, +0.103] |            +0.724 |
| Foresight function model                                 | Baseline: fix history, then size | 5%           |        -0.019 | [-0.054, +0.014] |            +0.113 |
| Foresight function model                                 | Baseline: fix history, then size | 20%          |        +0.030 | [-0.032, +0.097] |            +0.821 |
| Foresight function model                                 | Baseline: function size (LOC)    | 5%           |        +0.062 | [+0.031, +0.101] |            +1.000 |
| Foresight function model                                 | Baseline: function size (LOC)    | 20%          |        +0.131 | [+0.076, +0.193] |            +1.000 |
| Foresight per line                                       | Baseline: function fix history   | 5%           |        +0.004 | [-0.035, +0.040] |            +0.573 |
| Foresight per line                                       | Baseline: function fix history   | 20%          |        +0.079 | [+0.015, +0.150] |            +0.991 |
| Foresight per line                                       | Fix history per line             | 5%           |        +0.026 | [-0.016, +0.071] |            +0.869 |
| Foresight per line                                       | Fix history per line             | 20%          |        +0.097 | [+0.017, +0.178] |            +0.994 |
| Foresight per line                                       | Baseline: fix history, then size | 5%           |        +0.010 | [-0.030, +0.045] |            +0.679 |
| Foresight per line                                       | Baseline: fix history, then size | 20%          |        +0.104 | [+0.032, +0.180] |            +0.999 |
| Foresight per line                                       | Baseline: function size (LOC)    | 5%           |        +0.091 | [+0.057, +0.129] |            +1.000 |
| Foresight per line                                       | Baseline: function size (LOC)    | 20%          |        +0.204 | [+0.130, +0.283] |            +1.000 |
| Hybrid per line: fixed before first, then model per line | Baseline: function fix history   | 5%           |        +0.007 | [-0.023, +0.035] |            +0.639 |
| Hybrid per line: fixed before first, then model per line | Baseline: function fix history   | 20%          |        +0.077 | [+0.024, +0.139] |            +0.997 |
| Hybrid per line: fixed before first, then model per line | Fix history per line             | 5%           |        +0.029 | [-0.015, +0.074] |            +0.885 |
| Hybrid per line: fixed before first, then model per line | Fix history per line             | 20%          |        +0.095 | [+0.022, +0.173] |            +0.992 |
| Hybrid per line: fixed before first, then model per line | Baseline: fix history, then size | 5%           |        +0.012 | [-0.021, +0.043] |            +0.759 |
| Hybrid per line: fixed before first, then model per line | Baseline: fix history, then size | 20%          |        +0.102 | [+0.044, +0.169] |            +0.999 |
| Hybrid per line: fixed before first, then model per line | Baseline: function size (LOC)    | 5%           |        +0.094 | [+0.053, +0.138] |            +1.000 |
| Hybrid per line: fixed before first, then model per line | Baseline: function size (LOC)    | 20%          |        +0.203 | [+0.128, +0.284] |            +1.000 |

## Most important features (share of gain)

|                        |   share |
|:-----------------------|--------:|
| f_proj_files           |   0.107 |
| hop2_mean_f_sec_decay  |   0.050 |
| pct_fn_loc             |   0.045 |
| f_proj_commits_365     |   0.042 |
| loc                    |   0.037 |
| f_age_days             |   0.035 |
| f_pct_days_since_last  |   0.031 |
| f_days_since_last      |   0.030 |
| hop2_mean_fn_sec_decay |   0.028 |
| f_dir_commits_365      |   0.027 |
| f_pct_sec_decay        |   0.022 |
| fns_in_file            |   0.021 |
| f_pct_dir_sec_decay    |   0.019 |
| f_proj_sec_365         |   0.019 |
| callee_max_f_sec_decay |   0.019 |
