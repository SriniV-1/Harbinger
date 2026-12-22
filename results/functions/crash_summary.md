# Which functions will crash next? (crash-site labels)

Positives: functions named in the top 3 crash frames of an OSS-Fuzz vulnerability fixed in the next 90 days (920 positives in 2,840,686 scored function-forecasts). All models are scored on crash labels.

|                                               |   top 1% |   top 5% |   20% of lines |
|:----------------------------------------------|---------:|---------:|---------------:|
| Model trained on crash sites                  |    0.327 |    0.542 |          0.571 |
| Model trained on patch sites                  |    0.136 |    0.345 |          0.323 |
| Baseline: function fix history                |    0.088 |    0.183 |          0.280 |
| Baseline: function size (LOC)                 |    0.089 |    0.276 |          0.129 |
| Baseline: fix history, then size              |    0.129 |    0.293 |          0.234 |
| Crash model per line                          |    0.254 |    0.418 |          0.662 |
| Patch model per line                          |    0.061 |    0.220 |          0.424 |
| Crash ranker (LambdaRank per project-quarter) |    0.332 |    0.565 |          0.588 |

| model                                         | vs                               | budget       |   diff | 95% CI           |
|:----------------------------------------------|:---------------------------------|:-------------|-------:|:-----------------|
| Model trained on crash sites                  | Model trained on patch sites     | 1%           | +0.191 | [+0.144, +0.241] |
| Model trained on crash sites                  | Model trained on patch sites     | 5%           | +0.198 | [+0.152, +0.252] |
| Model trained on crash sites                  | Baseline: fix history, then size | 5%           | +0.249 | [+0.196, +0.309] |
| Crash model per line                          | Patch model per line             | 20% of lines | +0.238 | [+0.192, +0.288] |
| Crash ranker (LambdaRank per project-quarter) | Model trained on crash sites     | 1%           | +0.004 | [-0.016, +0.024] |
| Crash ranker (LambdaRank per project-quarter) | Model trained on crash sites     | 5%           | +0.023 | [+0.002, +0.044] |
