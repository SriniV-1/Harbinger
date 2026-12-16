# Crash-site forecasting at OSS-Fuzz scale

Projects: 63 (of 63 listed; others had no C/C++ majority, failed to clone, or no crash labels); scored quarters 2023-04-01 to 2026-07-01 (14); 4,312,298 function-forecasts; 888 crash-site positives in 46 projects. Same features, model and protocol as results/functions/crash_summary.md, streamed so it fits in memory.

|                                  |   top 1% |   top 5% |   20% of lines |
|:---------------------------------|---------:|---------:|---------------:|
| Harbinger crash model            |    0.265 |    0.518 |          0.521 |
| Baseline: fix history, then size |    0.125 |    0.283 |          0.218 |

| budget   |   model minus baseline | 95% CI           |
|:---------|-----------------------:|:-----------------|
| top 1%   |                  0.14  | [+0.103, +0.177] |
| top 5%   |                  0.235 | [+0.188, +0.282] |
