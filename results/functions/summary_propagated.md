# Function-level backtest: which functions get the next security fix?

Projects: 24 · evaluation cutoffs: 19 · function-forecasts scored: 2,840,656 · functions that got a security fix: 724

Recall is measured within each project's ranking for each forecast date.

|                                 |   brier |   avg_precision |   recall_top1pct |   recall_top5pct |   positives |        files |
|:--------------------------------|--------:|----------------:|-----------------:|-----------------:|------------:|-------------:|
| Foresight function model        |  0.0003 |          0.0063 |           0.1008 |           0.3108 |    724.0000 | 2840656.0000 |
| Baseline: function fix history  |  0.0004 |          0.0026 |           0.1271 |           0.2942 |    724.0000 | 2840656.0000 |
| Baseline: file fix history      |  0.0004 |          0.0015 |           0.0566 |           0.2169 |    724.0000 | 2840656.0000 |
| Baseline: file churn            |  0.0003 |          0.0005 |           0.0525 |           0.1782 |    724.0000 | 2840656.0000 |
| Baseline: function size (LOC)   |  0.0003 |          0.0015 |           0.0967 |           0.2831 |    724.0000 | 2840656.0000 |
| Baseline: cyclomatic complexity |  0.0003 |          0.0012 |           0.0967 |           0.2680 |    724.0000 | 2840656.0000 |

## Is the lead real? (cluster bootstrap over project-quarters, 2,000 resamples)

| vs                              | top   |   recall diff | 95% CI           |   P(model better) |
|:--------------------------------|:------|--------------:|:-----------------|------------------:|
| Baseline: function fix history  | 1%    |        -0.026 | [-0.062, +0.005] |            +0.046 |
| Baseline: function fix history  | 5%    |        +0.017 | [-0.038, +0.073] |            +0.710 |
| Baseline: file fix history      | 1%    |        +0.044 | [+0.005, +0.081] |            +0.982 |
| Baseline: file fix history      | 5%    |        +0.094 | [+0.028, +0.153] |            +0.997 |
| Baseline: file churn            | 1%    |        +0.048 | [+0.010, +0.084] |            +0.991 |
| Baseline: file churn            | 5%    |        +0.133 | [+0.055, +0.204] |            +0.999 |
| Baseline: function size (LOC)   | 1%    |        +0.004 | [-0.027, +0.032] |            +0.591 |
| Baseline: function size (LOC)   | 5%    |        +0.028 | [-0.025, +0.086] |            +0.828 |
| Baseline: cyclomatic complexity | 1%    |        +0.004 | [-0.022, +0.031] |            +0.600 |
| Baseline: cyclomatic complexity | 5%    |        +0.043 | [-0.006, +0.096] |            +0.956 |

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
