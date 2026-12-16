# Coverage sensor: does OSS-Fuzz's own coverage improve crash-site forecasts?

Projects: 63; scored cutoffs 2023-04-01 to 2026-07-01 (14 quarters), 4,312,298 function-forecasts, 888 crash-site positives. Coverage report matched for 29.7% of scored functions.

|                                        |   top 1% |   top 5% |   20% of lines |
|:---------------------------------------|---------:|---------:|---------------:|
| Crash model, usual features            |    0.253 |    0.534 |          0.521 |
| Crash model + OSS-Fuzz coverage sensor |    0.251 |    0.505 |          0.515 |
| Baseline: fix history, then size       |    0.125 |    0.283 |          0.218 |

| budget   |   coverage minus usual | 95% CI           |
|:---------|-----------------------:|:-----------------|
| top 1%   |                 -0.002 | [-0.025, +0.022] |
| top 5%   |                 -0.029 | [-0.053, -0.005] |

## The fuzzer frontier

Crash-site rate in the next 90 days by coverage state at the cutoff (functions with a matched report; average 0.45 per 1,000).

|                              |   functions |   crash_sites |   rate per 1,000 |   vs average |
|:-----------------------------|------------:|--------------:|-----------------:|-------------:|
| covered, coverage grew       |    16722.00 |         40.00 |             2.39 |         5.31 |
| newly reached (last 90 days) |    30885.00 |         67.00 |             2.17 |         4.82 |
| covered before and now       |   401616.00 |        287.00 |             0.71 |         1.59 |
| not reached by any fuzzer    |   830529.00 |        182.00 |             0.22 |         0.49 |
