# Ablation: call-graph and reachability features

| features             |   top 1% |   top 5% |   per line @ 20% of lines |
|:---------------------|---------:|---------:|--------------------------:|
| Full model           |    0.104 |    0.298 |                     0.343 |
| No fuzz reachability |    0.104 |    0.291 |                     0.349 |
| No call graph at all |    0.106 |    0.290 |                     0.341 |

Positive = the full model is better (paired cluster bootstrap over project-quarters).

| removed              | metric       |   full minus ablated | 95% CI           |
|:---------------------|:-------------|---------------------:|:-----------------|
| No fuzz reachability | top 1%       |               +0.000 | [-0.014, +0.015] |
| No fuzz reachability | top 5%       |               +0.007 | [-0.020, +0.033] |
| No fuzz reachability | 20% of lines |               -0.007 | [-0.038, +0.024] |
| No call graph at all | top 1%       |               -0.003 | [-0.024, +0.018] |
| No call graph at all | top 5%       |               +0.008 | [-0.021, +0.037] |
| No call graph at all | 20% of lines |               +0.001 | [-0.032, +0.034] |
