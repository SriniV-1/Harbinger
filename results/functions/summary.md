# Function-level backtest: which functions get the next security fix?

Projects: 24 · evaluation cutoffs: 19 · function-forecasts scored: 2,840,656 · functions that got a security fix: 724

Recall is measured within each project's ranking for each forecast date.

|                                 |   brier |   avg_precision |   recall_top1pct |   recall_top5pct |   positives |        files |
|:--------------------------------|--------:|----------------:|-----------------:|-----------------:|------------:|-------------:|
| Harbinger function model        |  0.0003 |          0.0076 |           0.1133 |           0.2997 |    724.0000 | 2840656.0000 |
| Baseline: function fix history  |  0.0004 |          0.0026 |           0.1271 |           0.2942 |    724.0000 | 2840656.0000 |
| Baseline: file fix history      |  0.0004 |          0.0015 |           0.0566 |           0.2169 |    724.0000 | 2840656.0000 |
| Baseline: file churn            |  0.0003 |          0.0005 |           0.0525 |           0.1782 |    724.0000 | 2840656.0000 |
| Baseline: function size (LOC)   |  0.0003 |          0.0015 |           0.0967 |           0.2831 |    724.0000 | 2840656.0000 |
| Baseline: cyclomatic complexity |  0.0003 |          0.0012 |           0.0967 |           0.2680 |    724.0000 | 2840656.0000 |

## Is the lead real? (cluster bootstrap over project-quarters, 2,000 resamples)

| vs                              | top   |   recall diff | 95% CI           |   P(model better) |
|:--------------------------------|:------|--------------:|:-----------------|------------------:|
| Baseline: function fix history  | 1%    |        -0.014 | [-0.053, +0.020] |            +0.212 |
| Baseline: function fix history  | 5%    |        +0.006 | [-0.048, +0.059] |            +0.576 |
| Baseline: file fix history      | 1%    |        +0.057 | [+0.016, +0.094] |            +0.994 |
| Baseline: file fix history      | 5%    |        +0.083 | [+0.011, +0.145] |            +0.992 |
| Baseline: file churn            | 1%    |        +0.061 | [+0.023, +0.097] |            +0.998 |
| Baseline: file churn            | 5%    |        +0.122 | [+0.044, +0.194] |            +0.999 |
| Baseline: function size (LOC)   | 1%    |        +0.017 | [-0.016, +0.049] |            +0.822 |
| Baseline: function size (LOC)   | 5%    |        +0.017 | [-0.030, +0.070] |            +0.732 |
| Baseline: cyclomatic complexity | 1%    |        +0.017 | [-0.013, +0.050] |            +0.846 |
| Baseline: cyclomatic complexity | 5%    |        +0.032 | [-0.014, +0.081] |            +0.914 |

## Most important features (share of gain)

|                       |   share |
|:----------------------|--------:|
| f_proj_files          |   0.108 |
| pct_fn_loc            |   0.078 |
| f_proj_commits_365    |   0.052 |
| f_sec_decay           |   0.050 |
| f_days_since_last     |   0.040 |
| f_dir_sec_decay       |   0.040 |
| f_age_days            |   0.038 |
| f_pct_days_since_last |   0.028 |
| fns_in_file           |   0.028 |
| f_proj_sec_365        |   0.027 |
| f_pct_sec_decay       |   0.027 |
| f_dir_commits_365     |   0.027 |
| f_pct_n_commits_all   |   0.025 |
| loc                   |   0.025 |
| f_pct_age_days        |   0.023 |
