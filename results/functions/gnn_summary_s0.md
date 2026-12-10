# Call-graph GNN vs LightGBM (function level)

2,840,656 function-forecasts, 724 fixed functions, 19 cutoffs. GNN retrained every 4 cutoffs, 15 epochs, seed 0.

|                                |    brier |   avg_precision |   recall_top1pct |   recall_top5pct |   positives |        files |
|:-------------------------------|---------:|----------------:|-----------------:|-----------------:|------------:|-------------:|
| Call-graph GNN                 |   0.0019 |          0.0034 |           0.0884 |           0.2472 |    724.0000 | 2840656.0000 |
| LightGBM function model        |   0.0003 |          0.0076 |           0.1133 |           0.2997 |    724.0000 | 2840656.0000 |
| Ensemble (rank average)        | nan      |          0.0016 |           0.1146 |           0.2887 |    724.0000 | 2840656.0000 |
| Baseline: function fix history |   0.0004 |          0.0026 |           0.1271 |           0.2942 |    724.0000 | 2840656.0000 |
| Baseline: function size (LOC)  |   0.0003 |          0.0015 |           0.0967 |           0.2831 |    724.0000 | 2840656.0000 |

## Paired comparisons (cluster bootstrap over project-quarters)

| model                   | vs                             | top   |   recall diff | 95% CI           |   P(better) |
|:------------------------|:-------------------------------|:------|--------------:|:-----------------|------------:|
| Call-graph GNN          | LightGBM function model        | 1%    |        -0.025 | [-0.050, +0.000] |      +0.020 |
| Call-graph GNN          | LightGBM function model        | 5%    |        -0.052 | [-0.093, -0.014] |      +0.003 |
| Call-graph GNN          | Baseline: function fix history | 1%    |        -0.039 | [-0.076, -0.006] |      +0.009 |
| Call-graph GNN          | Baseline: function fix history | 5%    |        -0.047 | [-0.098, -0.002] |      +0.021 |
| Ensemble (rank average) | LightGBM function model        | 1%    |        +0.001 | [-0.018, +0.021] |      +0.533 |
| Ensemble (rank average) | LightGBM function model        | 5%    |        -0.011 | [-0.043, +0.018] |      +0.218 |
| Ensemble (rank average) | Baseline: function fix history | 1%    |        -0.012 | [-0.050, +0.020] |      +0.216 |
| Ensemble (rank average) | Baseline: function fix history | 5%    |        -0.006 | [-0.065, +0.049] |      +0.410 |
| Ensemble (rank average) | Baseline: function size (LOC)  | 1%    |        +0.018 | [-0.016, +0.051] |      +0.850 |
| Ensemble (rank average) | Baseline: function size (LOC)  | 5%    |        +0.006 | [-0.045, +0.059] |      +0.572 |
