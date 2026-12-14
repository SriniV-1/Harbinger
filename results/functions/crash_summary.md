# Which functions will crash next? (crash-site labels)

Positives: functions named in the top 3 crash frames of an OSS-Fuzz vulnerability fixed in the next 90 days (920 positives in 2,840,656 scored function-forecasts). All models are scored on crash labels.

|                                  |   top 1% |   top 5% |   20% of lines |
|:---------------------------------|---------:|---------:|---------------:|
| Model trained on crash sites     |    0.274 |    0.526 |          0.552 |
| Model trained on patch sites     |    0.129 |    0.347 |          0.315 |
| Baseline: function fix history   |    0.089 |    0.187 |          0.288 |
| Baseline: function size (LOC)    |    0.089 |    0.276 |          0.128 |
| Baseline: fix history, then size |    0.128 |    0.289 |          0.234 |
| Crash model per line             |    0.191 |    0.365 |          0.643 |
| Patch model per line             |    0.077 |    0.218 |          0.405 |

| model                        | vs                               | budget       |   diff | 95% CI           |
|:-----------------------------|:---------------------------------|:-------------|-------:|:-----------------|
| Model trained on crash sites | Model trained on patch sites     | 1%           | +0.145 | [+0.098, +0.194] |
| Model trained on crash sites | Model trained on patch sites     | 5%           | +0.179 | [+0.134, +0.229] |
| Model trained on crash sites | Baseline: fix history, then size | 5%           | +0.237 | [+0.185, +0.293] |
| Crash model per line         | Patch model per line             | 20% of lines | +0.238 | [+0.186, +0.293] |
