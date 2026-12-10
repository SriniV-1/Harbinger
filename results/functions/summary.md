# Function-level backtest: which functions get the next security fix?

Projects: 24 · evaluation cutoffs: 19 · function-forecasts scored: 2,840,656 · functions that got a security fix: 724

Recall is measured within each project's ranking for each forecast date.

|                                 |   brier |   avg_precision |   recall_top1pct |   recall_top5pct |   positives |        files |
|:--------------------------------|--------:|----------------:|-----------------:|-----------------:|------------:|-------------:|
| Foresight function model        |  0.0003 |          0.0076 |           0.1133 |           0.2997 |    724.0000 | 2840656.0000 |
| Baseline: function fix history  |  0.0004 |          0.0026 |           0.1271 |           0.2942 |    724.0000 | 2840656.0000 |
| Baseline: file fix history      |  0.0004 |          0.0015 |           0.0566 |           0.2169 |    724.0000 | 2840656.0000 |
| Baseline: file churn            |  0.0003 |          0.0005 |           0.0525 |           0.1782 |    724.0000 | 2840656.0000 |
| Baseline: function size (LOC)   |  0.0003 |          0.0015 |           0.0967 |           0.2831 |    724.0000 | 2840656.0000 |
| Baseline: cyclomatic complexity |  0.0003 |          0.0012 |           0.0967 |           0.2680 |    724.0000 | 2840656.0000 |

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
