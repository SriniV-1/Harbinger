# Coverage sensor: does OSS-Fuzz's own coverage improve crash-site forecasts?

Projects: 24; scored cutoffs 2023-04-01 to 2026-07-01 (14 quarters), 2,172,534 function-forecasts, 485 crash-site positives. Coverage report matched for 33.3% of scored functions.

|                                        |   top 1% |   top 5% |   20% of lines |
|:---------------------------------------|---------:|---------:|---------------:|
| Crash model, usual features            |    0.264 |    0.548 |          0.569 |
| Crash model + OSS-Fuzz coverage sensor |    0.274 |    0.538 |          0.573 |
| Baseline: fix history, then size       |    0.142 |    0.318 |          0.258 |

| budget   |   coverage minus usual | 95% CI           |
|:---------|-----------------------:|:-----------------|
| top 1%   |                   0.01 | [-0.019, +0.041] |
| top 5%   |                  -0.01 | [-0.047, +0.028] |
