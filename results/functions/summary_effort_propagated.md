# Function-level backtest: which functions get the next security fix?

Projects: 24 · evaluation cutoffs: 19 · function-forecasts scored: 2,840,656 · functions that got a security fix: 724

Recall is measured within each project's ranking for each forecast date.

|                                  |   brier |   avg_precision |   recall_top1pct |   recall_top5pct |   positives |        files |
|:---------------------------------|--------:|----------------:|-----------------:|-----------------:|------------:|-------------:|
| Foresight function model         |  0.0003 |          0.0061 |           0.1036 |           0.2983 |    724.0000 | 2840656.0000 |
| Baseline: function fix history   |  0.0004 |          0.0026 |           0.1008 |           0.1809 |    724.0000 | 2840656.0000 |
| Baseline: file fix history       |  0.0004 |          0.0015 |           0.0331 |           0.1340 |    724.0000 | 2840656.0000 |
| Baseline: file churn             |  0.0003 |          0.0005 |           0.0262 |           0.1340 |    724.0000 | 2840656.0000 |
| Baseline: function size (LOC)    |  0.0003 |          0.0015 |           0.0967 |           0.2845 |    724.0000 | 2840656.0000 |
| Baseline: cyclomatic complexity  |  0.0003 |          0.0012 |           0.0939 |           0.2680 |    724.0000 | 2840656.0000 |
| Baseline: fix history, then size |  0.0004 |          0.0027 |           0.1271 |           0.2942 |    724.0000 | 2840656.0000 |

## Is the lead real? (cluster bootstrap over project-quarters, 2,000 resamples)

| vs                               | top   |   recall diff | 95% CI           |   P(model better) |
|:---------------------------------|:------|--------------:|:-----------------|------------------:|
| Baseline: function fix history   | 1%    |        +0.003 | [-0.034, +0.036] |            +0.558 |
| Baseline: function fix history   | 5%    |        +0.117 | [+0.059, +0.176] |            +1.000 |
| Baseline: file fix history       | 1%    |        +0.070 | [+0.028, +0.109] |            +0.999 |
| Baseline: file fix history       | 5%    |        +0.164 | [+0.096, +0.226] |            +1.000 |
| Baseline: file churn             | 1%    |        +0.077 | [+0.050, +0.109] |            +1.000 |
| Baseline: file churn             | 5%    |        +0.164 | [+0.091, +0.233] |            +1.000 |
| Baseline: function size (LOC)    | 1%    |        +0.007 | [-0.024, +0.037] |            +0.662 |
| Baseline: function size (LOC)    | 5%    |        +0.014 | [-0.039, +0.074] |            +0.674 |
| Baseline: cyclomatic complexity  | 1%    |        +0.010 | [-0.018, +0.042] |            +0.722 |
| Baseline: cyclomatic complexity  | 5%    |        +0.030 | [-0.022, +0.085] |            +0.873 |
| Baseline: fix history, then size | 1%    |        -0.023 | [-0.059, +0.006] |            +0.054 |
| Baseline: fix history, then size | 5%    |        +0.004 | [-0.055, +0.064] |            +0.540 |

## Effort-aware: share of fixed functions found after reading X% of the code

A reviewer reads functions in ranked order until a budget of lines is spent. Ranking big functions first is no longer free. 'per line' variants rank by forecast divided by function length.

|                                                    |   recall @ 1% of lines |   recall @ 5% of lines |   recall @ 20% of lines |
|:---------------------------------------------------|-----------------------:|-----------------------:|------------------------:|
| Foresight function model                           |                  0.021 |                  0.072 |                   0.275 |
| Baseline: function fix history                     |                  0.029 |                  0.108 |                   0.271 |
| Baseline: file fix history                         |                  0.018 |                  0.086 |                   0.329 |
| Baseline: file churn                               |                  0.023 |                  0.093 |                   0.329 |
| Baseline: function size (LOC)                      |                  0.003 |                  0.021 |                   0.145 |
| Baseline: cyclomatic complexity                    |                  0.003 |                  0.019 |                   0.144 |
| Baseline: fix history, then size                   |                  0.022 |                  0.102 |                   0.246 |
| Foresight per line                                 |                  0.032 |                  0.110 |                   0.343 |
| Fix history per line                               |                  0.023 |                  0.086 |                   0.253 |
| Foresight trained with 1/LOC^0.5 weights           |                  0.018 |                  0.075 |                   0.269 |
| Foresight trained with 1/LOC^1 weights             |                  0.023 |                  0.081 |                   0.282 |
| Foresight trained with 1/LOC^0.5 weights, per line |                  0.028 |                  0.099 |                   0.326 |
| Foresight trained with 1/LOC^1 weights, per line   |                  0.026 |                  0.115 |                   0.334 |

| model                                              | vs                               | lines read   |   recall diff | 95% CI           |   P(model better) |
|:---------------------------------------------------|:---------------------------------|:-------------|--------------:|:-----------------|------------------:|
| Foresight function model                           | Baseline: function fix history   | 5%           |        -0.036 | [-0.071, -0.003] |            +0.017 |
| Foresight function model                           | Baseline: function fix history   | 20%          |        +0.004 | [-0.056, +0.068] |            +0.540 |
| Foresight function model                           | Fix history per line             | 5%           |        -0.014 | [-0.057, +0.032] |            +0.253 |
| Foresight function model                           | Fix history per line             | 20%          |        +0.022 | [-0.053, +0.097] |            +0.715 |
| Foresight function model                           | Baseline: fix history, then size | 5%           |        -0.030 | [-0.065, +0.003] |            +0.034 |
| Foresight function model                           | Baseline: fix history, then size | 20%          |        +0.029 | [-0.032, +0.093] |            +0.815 |
| Foresight function model                           | Baseline: function size (LOC)    | 5%           |        +0.051 | [+0.023, +0.086] |            +1.000 |
| Foresight function model                           | Baseline: function size (LOC)    | 20%          |        +0.130 | [+0.079, +0.191] |            +1.000 |
| Foresight per line                                 | Baseline: function fix history   | 5%           |        +0.003 | [-0.039, +0.044] |            +0.539 |
| Foresight per line                                 | Baseline: function fix history   | 20%          |        +0.072 | [+0.007, +0.144] |            +0.984 |
| Foresight per line                                 | Fix history per line             | 5%           |        +0.025 | [-0.022, +0.075] |            +0.840 |
| Foresight per line                                 | Fix history per line             | 20%          |        +0.090 | [+0.011, +0.171] |            +0.987 |
| Foresight per line                                 | Baseline: fix history, then size | 5%           |        +0.008 | [-0.035, +0.051] |            +0.636 |
| Foresight per line                                 | Baseline: fix history, then size | 20%          |        +0.097 | [+0.027, +0.173] |            +0.997 |
| Foresight per line                                 | Baseline: function size (LOC)    | 5%           |        +0.090 | [+0.052, +0.135] |            +1.000 |
| Foresight per line                                 | Baseline: function size (LOC)    | 20%          |        +0.198 | [+0.124, +0.274] |            +1.000 |
| Foresight trained with 1/LOC^0.5 weights, per line | Baseline: function fix history   | 5%           |        -0.008 | [-0.048, +0.030] |            +0.312 |
| Foresight trained with 1/LOC^0.5 weights, per line | Baseline: function fix history   | 20%          |        +0.055 | [-0.011, +0.125] |            +0.951 |
| Foresight trained with 1/LOC^0.5 weights, per line | Fix history per line             | 5%           |        +0.014 | [-0.030, +0.058] |            +0.740 |
| Foresight trained with 1/LOC^0.5 weights, per line | Fix history per line             | 20%          |        +0.073 | [-0.009, +0.157] |            +0.956 |
| Foresight trained with 1/LOC^0.5 weights, per line | Baseline: fix history, then size | 5%           |        -0.003 | [-0.045, +0.036] |            +0.434 |
| Foresight trained with 1/LOC^0.5 weights, per line | Baseline: fix history, then size | 20%          |        +0.080 | [+0.014, +0.155] |            +0.994 |
| Foresight trained with 1/LOC^0.5 weights, per line | Baseline: function size (LOC)    | 5%           |        +0.079 | [+0.044, +0.117] |            +1.000 |
| Foresight trained with 1/LOC^0.5 weights, per line | Baseline: function size (LOC)    | 20%          |        +0.181 | [+0.112, +0.256] |            +1.000 |
| Foresight trained with 1/LOC^1 weights, per line   | Baseline: function fix history   | 5%           |        +0.007 | [-0.034, +0.045] |            +0.630 |
| Foresight trained with 1/LOC^1 weights, per line   | Baseline: function fix history   | 20%          |        +0.064 | [+0.000, +0.132] |            +0.974 |
| Foresight trained with 1/LOC^1 weights, per line   | Fix history per line             | 5%           |        +0.029 | [-0.016, +0.072] |            +0.904 |
| Foresight trained with 1/LOC^1 weights, per line   | Fix history per line             | 20%          |        +0.081 | [+0.005, +0.162] |            +0.984 |
| Foresight trained with 1/LOC^1 weights, per line   | Baseline: fix history, then size | 5%           |        +0.012 | [-0.031, +0.049] |            +0.717 |
| Foresight trained with 1/LOC^1 weights, per line   | Baseline: fix history, then size | 20%          |        +0.088 | [+0.022, +0.159] |            +0.997 |
| Foresight trained with 1/LOC^1 weights, per line   | Baseline: function size (LOC)    | 5%           |        +0.094 | [+0.056, +0.137] |            +1.000 |
| Foresight trained with 1/LOC^1 weights, per line   | Baseline: function size (LOC)    | 20%          |        +0.189 | [+0.124, +0.262] |            +1.000 |

## Most important features (share of gain)

|                        |   share |
|:-----------------------|--------:|
| f_proj_files           |   0.106 |
| pct_fn_loc             |   0.056 |
| f_proj_commits_365     |   0.040 |
| hop2_mean_f_sec_decay  |   0.039 |
| f_age_days             |   0.038 |
| f_pct_days_since_last  |   0.032 |
| loc                    |   0.029 |
| f_days_since_last      |   0.028 |
| fns_in_file            |   0.027 |
| f_dir_commits_365      |   0.025 |
| f_dir_sec_decay        |   0.023 |
| callee_max_f_sec_decay |   0.022 |
| hop2_mean_fn_sec_decay |   0.022 |
| f_pct_sec_decay        |   0.019 |
| f_pct_dir_sec_decay    |   0.018 |
