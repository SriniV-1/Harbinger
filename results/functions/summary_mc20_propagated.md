# Function-level backtest: which functions get the next security fix?

Projects: 24 · evaluation cutoffs: 19 · function-forecasts scored: 2,840,656 · functions that got a security fix: 724

Recall is measured within each project's ranking for each forecast date.

|                                 |   brier |   avg_precision |   recall_top1pct |   recall_top5pct |   positives |        files |
|:--------------------------------|--------:|----------------:|-----------------:|-----------------:|------------:|-------------:|
| Foresight function model        |  0.0003 |          0.0058 |           0.1036 |           0.3011 |    724.0000 | 2840656.0000 |
| Baseline: function fix history  |  0.0004 |          0.0026 |           0.1271 |           0.2942 |    724.0000 | 2840656.0000 |
| Baseline: file fix history      |  0.0004 |          0.0015 |           0.0566 |           0.2169 |    724.0000 | 2840656.0000 |
| Baseline: file churn            |  0.0003 |          0.0005 |           0.0525 |           0.1782 |    724.0000 | 2840656.0000 |
| Baseline: function size (LOC)   |  0.0003 |          0.0015 |           0.0967 |           0.2831 |    724.0000 | 2840656.0000 |
| Baseline: cyclomatic complexity |  0.0003 |          0.0012 |           0.0967 |           0.2680 |    724.0000 | 2840656.0000 |

## Is the lead real? (cluster bootstrap over project-quarters, 2,000 resamples)

| vs                              | top   |   recall diff | 95% CI           |   P(model better) |
|:--------------------------------|:------|--------------:|:-----------------|------------------:|
| Baseline: function fix history  | 1%    |        -0.023 | [-0.052, +0.003] |            +0.043 |
| Baseline: function fix history  | 5%    |        +0.007 | [-0.052, +0.066] |            +0.579 |
| Baseline: file fix history      | 1%    |        +0.047 | [+0.017, +0.080] |            +0.999 |
| Baseline: file fix history      | 5%    |        +0.084 | [+0.022, +0.140] |            +0.998 |
| Baseline: file churn            | 1%    |        +0.051 | [+0.020, +0.084] |            +0.999 |
| Baseline: file churn            | 5%    |        +0.123 | [+0.048, +0.192] |            +0.999 |
| Baseline: function size (LOC)   | 1%    |        +0.007 | [-0.022, +0.037] |            +0.674 |
| Baseline: function size (LOC)   | 5%    |        +0.018 | [-0.038, +0.077] |            +0.721 |
| Baseline: cyclomatic complexity | 1%    |        +0.007 | [-0.021, +0.038] |            +0.669 |
| Baseline: cyclomatic complexity | 5%    |        +0.033 | [-0.018, +0.089] |            +0.889 |

## Most important features (share of gain)

|                        |   share |
|:-----------------------|--------:|
| f_proj_files           |   0.108 |
| pct_fn_loc             |   0.056 |
| hop2_mean_f_sec_decay  |   0.040 |
| f_proj_commits_365     |   0.039 |
| f_age_days             |   0.037 |
| f_pct_days_since_last  |   0.032 |
| f_days_since_last      |   0.030 |
| loc                    |   0.028 |
| fns_in_file            |   0.025 |
| f_dir_commits_365      |   0.025 |
| callee_max_f_sec_decay |   0.023 |
| f_dir_sec_decay        |   0.023 |
| hop2_mean_fn_sec_decay |   0.023 |
| f_pct_sec_decay        |   0.020 |
| f_pct_dir_sec_decay    |   0.018 |
