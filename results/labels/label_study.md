# The wrong-answer problem: label definitions change the leaderboard

Same 2,840,656 walk-forward function-forecasts (24 projects, quarterly 2022-2026), scored against four definitions of where the next security failure lands within 90 days. Positives: patch 724, crash 920, either 1,506, both 138. Only 138 of 1,506 positive function-quarters (9%) are both a patch site and a crash site.

## Recall by definition (rank in brackets)

### Recall in the top 1% of functions

| model                            | patch     | crash     | either    | both      |
|:---------------------------------|:----------|:----------|:----------|:----------|
| Baseline: fix history            | 9.9% (3)  | 8.9% (4)  | 8.7% (5)  | 16.7% (4) |
| Baseline: fix history, then size | 12.8% (1) | 12.8% (3) | 12.2% (2) | 20.3% (2) |
| Baseline: size                   | 9.7% (5)  | 8.9% (4)  | 8.9% (4)  | 13.0% (5) |
| Trained on crash sites           | 9.8% (4)  | 27.4% (1) | 19.3% (1) | 23.2% (1) |
| Trained on patch sites           | 10.4% (2) | 12.9% (2) | 11.3% (3) | 17.4% (3) |

### Recall in the top 5% of functions

| model                            | patch     | crash     | either    | both      |
|:---------------------------------|:----------|:----------|:----------|:----------|
| Baseline: fix history            | 16.9% (5) | 18.7% (5) | 17.2% (5) | 25.4% (5) |
| Baseline: fix history, then size | 28.9% (3) | 28.9% (3) | 27.5% (3) | 44.2% (2) |
| Baseline: size                   | 28.5% (4) | 27.6% (4) | 27.0% (4) | 39.1% (4) |
| Trained on crash sites           | 30.0% (1) | 52.6% (1) | 42.2% (1) | 47.1% (1) |
| Trained on patch sites           | 29.8% (2) | 34.7% (2) | 31.7% (2) | 42.0% (3) |

### Recall in the 20% of lines

| model                            | patch     | crash     | either    | both      |
|:---------------------------------|:----------|:----------|:----------|:----------|
| Baseline: fix history            | 26.4% (3) | 28.8% (3) | 27.6% (3) | 29.0% (4) |
| Baseline: fix history, then size | 23.6% (4) | 23.4% (4) | 22.8% (4) | 31.2% (3) |
| Baseline: size                   | 14.5% (5) | 12.8% (5) | 13.1% (5) | 18.1% (5) |
| Trained on crash sites           | 34.1% (1) | 55.2% (1) | 45.7% (1) | 48.6% (1) |
| Trained on patch sites           | 27.5% (2) | 31.5% (2) | 29.2% (2) | 35.5% (2) |

## Head-to-heads with 95% bootstrap CIs

| definition   | comparison                                                 | budget   |   diff | CI               | verdict    |
|:-------------|:-----------------------------------------------------------|:---------|-------:|:-----------------|:-----------|
| patch        | Trained on crash sites vs Trained on patch sites           | top 1%   | -0.006 | [-0.033, +0.024] | tie        |
| patch        | Trained on crash sites vs Trained on patch sites           | top 5%   |  0.001 | [-0.049, +0.062] | tie        |
| patch        | Trained on patch sites vs Baseline: fix history, then size | top 1%   | -0.025 | [-0.060, +0.005] | tie        |
| patch        | Trained on patch sites vs Baseline: fix history, then size | top 5%   |  0.01  | [-0.047, +0.067] | tie        |
| patch        | Trained on crash sites vs Baseline: fix history, then size | top 1%   | -0.03  | [-0.065, +0.004] | tie        |
| patch        | Trained on crash sites vs Baseline: fix history, then size | top 5%   |  0.011 | [-0.038, +0.070] | tie        |
| crash        | Trained on crash sites vs Trained on patch sites           | top 1%   |  0.145 | [+0.098, +0.194] | first wins |
| crash        | Trained on crash sites vs Trained on patch sites           | top 5%   |  0.179 | [+0.134, +0.229] | first wins |
| crash        | Trained on patch sites vs Baseline: fix history, then size | top 1%   |  0.001 | [-0.019, +0.021] | tie        |
| crash        | Trained on patch sites vs Baseline: fix history, then size | top 5%   |  0.058 | [+0.026, +0.092] | first wins |
| crash        | Trained on crash sites vs Baseline: fix history, then size | top 1%   |  0.146 | [+0.103, +0.193] | first wins |
| crash        | Trained on crash sites vs Baseline: fix history, then size | top 5%   |  0.237 | [+0.185, +0.293] | first wins |
| either       | Trained on crash sites vs Trained on patch sites           | top 1%   |  0.08  | [+0.050, +0.113] | first wins |
| either       | Trained on crash sites vs Trained on patch sites           | top 5%   |  0.106 | [+0.069, +0.146] | first wins |
| either       | Trained on patch sites vs Baseline: fix history, then size | top 1%   | -0.009 | [-0.032, +0.012] | tie        |
| either       | Trained on patch sites vs Baseline: fix history, then size | top 5%   |  0.042 | [+0.006, +0.079] | first wins |
| either       | Trained on crash sites vs Baseline: fix history, then size | top 1%   |  0.072 | [+0.040, +0.105] | first wins |
| either       | Trained on crash sites vs Baseline: fix history, then size | top 5%   |  0.147 | [+0.103, +0.196] | first wins |
| both         | Trained on crash sites vs Trained on patch sites           | top 1%   |  0.058 | [-0.009, +0.124] | tie        |
| both         | Trained on crash sites vs Trained on patch sites           | top 5%   |  0.051 | [-0.033, +0.128] | tie        |
| both         | Trained on patch sites vs Baseline: fix history, then size | top 1%   | -0.029 | [-0.081, +0.025] | tie        |
| both         | Trained on patch sites vs Baseline: fix history, then size | top 5%   | -0.022 | [-0.114, +0.066] | tie        |
| both         | Trained on crash sites vs Baseline: fix history, then size | top 1%   |  0.029 | [-0.039, +0.101] | tie        |
| both         | Trained on crash sites vs Baseline: fix history, then size | top 5%   |  0.029 | [-0.074, +0.128] | tie        |

## Who leads, and which conclusions change

Top-1% leader by definition: patch: Baseline: fix history, then size; crash: Trained on crash sites; either: Trained on crash sites; both: Trained on crash sites.

- Trained on crash sites vs Baseline: fix history, then size (top 1%): patch tie (-3.0%), crash first wins (+14.6%), either first wins (+7.2%), both tie (+2.9%)
- Trained on crash sites vs Baseline: fix history, then size (top 5%): patch tie (+1.1%), crash first wins (+23.7%), either first wins (+14.7%), both tie (+2.9%)
- Trained on crash sites vs Trained on patch sites (top 1%): patch tie (-0.6%), crash first wins (+14.5%), either first wins (+8.0%), both tie (+5.8%)
- Trained on crash sites vs Trained on patch sites (top 5%): patch tie (+0.1%), crash first wins (+17.9%), either first wins (+10.6%), both tie (+5.1%)
- Trained on patch sites vs Baseline: fix history, then size (top 5%): patch tie (+1.0%), crash first wins (+5.8%), either first wins (+4.2%), both tie (-2.2%)

Outright reversals (each side significant under some definition): 0.

