# Function-level backtest: which functions get the next security fix?

Projects: 24 · evaluation cutoffs: 19 · function-forecasts scored: 2,840,656 · functions that got a security fix: 724

Recall is measured within each project's ranking for each forecast date.

|                                  |   brier |   avg_precision |   recall_top1pct |   recall_top5pct |   positives |        files |
|:---------------------------------|--------:|----------------:|-----------------:|-----------------:|------------:|-------------:|
| Foresight function model         |  0.0003 |          0.0063 |           0.1008 |           0.3108 |    724.0000 | 2840656.0000 |
| Baseline: function fix history   |  0.0004 |          0.0026 |           0.1008 |           0.1809 |    724.0000 | 2840656.0000 |
| Baseline: file fix history       |  0.0004 |          0.0015 |           0.0331 |           0.1340 |    724.0000 | 2840656.0000 |
| Baseline: file churn             |  0.0003 |          0.0005 |           0.0262 |           0.1340 |    724.0000 | 2840656.0000 |
| Baseline: function size (LOC)    |  0.0003 |          0.0015 |           0.0967 |           0.2845 |    724.0000 | 2840656.0000 |
| Baseline: cyclomatic complexity  |  0.0003 |          0.0012 |           0.0939 |           0.2680 |    724.0000 | 2840656.0000 |
| Baseline: fix history, then size |  0.0004 |          0.0027 |           0.1271 |           0.2942 |    724.0000 | 2840656.0000 |

## Is the lead real? (cluster bootstrap over project-quarters, 2,000 resamples)

| vs                               | top   |   recall diff | 95% CI           |   P(model better) |
|:---------------------------------|:------|--------------:|:-----------------|------------------:|
| Baseline: function fix history   | 1%    |        +0.000 | [-0.036, +0.035] |            +0.490 |
| Baseline: function fix history   | 5%    |        +0.130 | [+0.075, +0.186] |            +1.000 |
| Baseline: file fix history       | 1%    |        +0.068 | [+0.027, +0.106] |            +0.999 |
| Baseline: file fix history       | 5%    |        +0.177 | [+0.117, +0.235] |            +1.000 |
| Baseline: file churn             | 1%    |        +0.075 | [+0.045, +0.108] |            +1.000 |
| Baseline: file churn             | 5%    |        +0.177 | [+0.107, +0.244] |            +1.000 |
| Baseline: function size (LOC)    | 1%    |        +0.004 | [-0.027, +0.032] |            +0.591 |
| Baseline: function size (LOC)    | 5%    |        +0.026 | [-0.026, +0.084] |            +0.818 |
| Baseline: cyclomatic complexity  | 1%    |        +0.007 | [-0.019, +0.034] |            +0.676 |
| Baseline: cyclomatic complexity  | 5%    |        +0.043 | [-0.006, +0.096] |            +0.956 |
| Baseline: fix history, then size | 1%    |        -0.026 | [-0.062, +0.005] |            +0.046 |
| Baseline: fix history, then size | 5%    |        +0.017 | [-0.038, +0.073] |            +0.710 |

## Effort-aware: share of fixed functions found after reading X% of the code

A reviewer reads functions in ranked order until a budget of lines is spent. Ranking big functions first is no longer free. 'per line' variants rank by forecast divided by function length.

|                                  |   recall @ 1% of lines |   recall @ 5% of lines |   recall @ 20% of lines |
|:---------------------------------|-----------------------:|-----------------------:|------------------------:|
| Foresight function model         |                  0.022 |                  0.075 |                   0.290 |
| Baseline: function fix history   |                  0.029 |                  0.108 |                   0.271 |
| Baseline: file fix history       |                  0.018 |                  0.086 |                   0.329 |
| Baseline: file churn             |                  0.023 |                  0.093 |                   0.329 |
| Baseline: function size (LOC)    |                  0.003 |                  0.021 |                   0.145 |
| Baseline: cyclomatic complexity  |                  0.003 |                  0.019 |                   0.144 |
| Baseline: fix history, then size |                  0.022 |                  0.102 |                   0.246 |
| Foresight per line               |                  0.033 |                  0.106 |                   0.343 |
| Fix history per line             |                  0.023 |                  0.086 |                   0.253 |

| model                    | vs                               | lines read   |   recall diff | 95% CI           |   P(model better) |
|:-------------------------|:---------------------------------|:-------------|--------------:|:-----------------|------------------:|
| Foresight function model | Baseline: function fix history   | 5%           |        -0.033 | [-0.069, +0.003] |            +0.035 |
| Foresight function model | Baseline: function fix history   | 20%          |        +0.019 | [-0.040, +0.083] |            +0.725 |
| Foresight function model | Fix history per line             | 5%           |        -0.011 | [-0.055, +0.034] |            +0.299 |
| Foresight function model | Fix history per line             | 20%          |        +0.037 | [-0.041, +0.116] |            +0.818 |
| Foresight function model | Baseline: fix history, then size | 5%           |        -0.028 | [-0.065, +0.008] |            +0.062 |
| Foresight function model | Baseline: fix history, then size | 20%          |        +0.044 | [-0.014, +0.109] |            +0.923 |
| Foresight function model | Baseline: function size (LOC)    | 5%           |        +0.054 | [+0.025, +0.090] |            +1.000 |
| Foresight function model | Baseline: function size (LOC)    | 20%          |        +0.145 | [+0.089, +0.208] |            +1.000 |
| Foresight per line       | Baseline: function fix history   | 5%           |        -0.001 | [-0.039, +0.037] |            +0.460 |
| Foresight per line       | Baseline: function fix history   | 20%          |        +0.072 | [+0.005, +0.145] |            +0.983 |
| Foresight per line       | Fix history per line             | 5%           |        +0.021 | [-0.022, +0.067] |            +0.822 |
| Foresight per line       | Fix history per line             | 20%          |        +0.090 | [+0.008, +0.172] |            +0.982 |
| Foresight per line       | Baseline: fix history, then size | 5%           |        +0.004 | [-0.035, +0.043] |            +0.564 |
| Foresight per line       | Baseline: fix history, then size | 20%          |        +0.097 | [+0.025, +0.172] |            +0.997 |
| Foresight per line       | Baseline: function size (LOC)    | 5%           |        +0.086 | [+0.050, +0.130] |            +1.000 |
| Foresight per line       | Baseline: function size (LOC)    | 20%          |        +0.198 | [+0.123, +0.273] |            +1.000 |

## Most important features (share of gain)

|                        |   share |
|:-----------------------|--------:|
| f_proj_files           |   0.106 |
| pct_fn_loc             |   0.056 |
| f_proj_commits_365     |   0.042 |
| hop2_mean_f_sec_decay  |   0.039 |
| f_age_days             |   0.037 |
| f_pct_days_since_last  |   0.032 |
| loc                    |   0.029 |
| f_days_since_last      |   0.029 |
| fns_in_file            |   0.027 |
| f_dir_commits_365      |   0.023 |
| callee_max_f_sec_decay |   0.023 |
| hop2_mean_fn_sec_decay |   0.023 |
| f_dir_sec_decay        |   0.022 |
| f_pct_dir_sec_decay    |   0.019 |
| f_pct_age_days         |   0.019 |
