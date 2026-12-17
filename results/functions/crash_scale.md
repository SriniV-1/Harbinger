# Crash-site forecasting at OSS-Fuzz scale

Projects: 276 (of 356 listed; others had no C/C++ majority, failed to clone, or no crash labels); scored quarters 2023-04-01 to 2026-07-01 (14); 22,093,563 function-forecasts; 1475 crash-site positives in 125 projects. Same features, model and protocol as results/functions/crash_summary.md, streamed so it fits in memory.

|                                  |   top 1% |   top 5% |   20% of lines |
|:---------------------------------|---------:|---------:|---------------:|
| Harbinger crash model            |    0.248 |    0.496 |          0.502 |
| Baseline: fix history, then size |    0.125 |    0.300 |          0.216 |

| budget   |   model minus baseline | 95% CI           |
|:---------|-----------------------:|:-----------------|
| top 1%   |                  0.123 | [+0.094, +0.151] |
| top 5%   |                  0.197 | [+0.159, +0.233] |
