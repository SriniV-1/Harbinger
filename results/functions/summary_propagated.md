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
