# Next-move forecaster: which action and which host does the attacker touch next?

Trained on 40 networks x planner+greedy attackers x 10 intrusions; tested on 20 new networks. Random and PPO-trained attackers never appear in training.

First table: the defender sees every attacker action (upper bound).

| attacker                      | forecaster                 |   next action top-1 |   next action top-3 |   next host top-1 |   next host top-3 |   decisions |   avg legal actions |   avg hosts |
|:------------------------------|:---------------------------|--------------------:|--------------------:|------------------:|------------------:|------------:|--------------------:|------------:|
| planner (seen type)           | Harbinger next-move model  |               0.872 |               0.974 |             0.875 |             0.978 |        1159 |              76.695 |      36.635 |
| planner (seen type)           | Greedy attacker's own rule |               0.286 |               0.824 |             0.284 |             0.824 |        1159 |              76.695 |      36.635 |
| planner (seen type)           | Stay near last host        |               0.301 |               0.619 |             0.657 |             0.696 |        1159 |              76.695 |      36.635 |
| planner (seen type)           | Uniform guess              |               0.016 |               0.046 |             0.047 |             0.130 |        1159 |              76.695 |      36.635 |
| greedy (seen type)            | Harbinger next-move model  |               0.808 |               0.850 |             0.814 |             0.866 |        1862 |              90.781 |      36.271 |
| greedy (seen type)            | Greedy attacker's own rule |               0.784 |               0.852 |             0.790 |             0.863 |        1862 |              90.781 |      36.271 |
| greedy (seen type)            | Stay near last host        |               0.334 |               0.550 |             0.593 |             0.635 |        1862 |              90.781 |      36.271 |
| greedy (seen type)            | Uniform guess              |               0.018 |               0.054 |             0.049 |             0.136 |        1862 |              90.781 |      36.271 |
| random (unseen)               | Harbinger next-move model  |               0.020 |               0.056 |             0.051 |             0.159 |        5875 |              70.050 |      34.386 |
| random (unseen)               | Greedy attacker's own rule |               0.012 |               0.045 |             0.017 |             0.112 |        5875 |              70.050 |      34.386 |
| random (unseen)               | Stay near last host        |               0.019 |               0.055 |             0.053 |             0.149 |        5875 |              70.050 |      34.386 |
| random (unseen)               | Uniform guess              |               0.018 |               0.053 |             0.052 |             0.145 |        5875 |              70.050 |      34.386 |
| PPO-trained attacker (unseen) | Harbinger next-move model  |               0.442 |               0.711 |             0.607 |             0.861 |        2486 |              70.862 |      35.809 |
| PPO-trained attacker (unseen) | Greedy attacker's own rule |               0.028 |               0.493 |             0.029 |             0.512 |        2486 |              70.862 |      35.809 |
| PPO-trained attacker (unseen) | Stay near last host        |               0.195 |               0.518 |             0.597 |             0.634 |        2486 |              70.862 |      35.809 |
| PPO-trained attacker (unseen) | Uniform guess              |               0.016 |               0.050 |             0.050 |             0.161 |        2486 |              70.862 |      35.809 |

## Partial telemetry: the defender sees only some attacker actions

Model retrained at each visibility level; it ranks moves legal from the state it can infer. 'true move visible' = share of decisions where the attacker's real next move is legal from that inferred state (otherwise a guaranteed miss). Intervals resample whole intrusions.

| actions seen   | attacker                      | forecaster                |   next host top-3 | 95% CI         |   true move visible |
|:---------------|:------------------------------|:--------------------------|------------------:|:---------------|--------------------:|
| 100%           | planner (seen type)           | Harbinger next-move model |             0.978 | [0.969, 0.986] |               1.000 |
| 100%           | planner (seen type)           | Stay near last host       |             0.696 | [0.656, 0.734] |               1.000 |
| 100%           | greedy (seen type)            | Harbinger next-move model |             0.866 | [0.823, 0.909] |               1.000 |
| 100%           | greedy (seen type)            | Stay near last host       |             0.635 | [0.593, 0.673] |               1.000 |
| 100%           | random (unseen)               | Harbinger next-move model |             0.159 | [0.141, 0.177] |               1.000 |
| 100%           | random (unseen)               | Stay near last host       |             0.149 | [0.133, 0.165] |               1.000 |
| 100%           | PPO-trained attacker (unseen) | Harbinger next-move model |             0.861 | [0.796, 0.914] |               1.000 |
| 100%           | PPO-trained attacker (unseen) | Stay near last host       |             0.634 | [0.580, 0.688] |               1.000 |
| 70%            | planner (seen type)           | Harbinger next-move model |             0.889 | [0.863, 0.912] |               0.907 |
| 70%            | planner (seen type)           | Stay near last host       |             0.616 | [0.567, 0.667] |               0.907 |
| 70%            | greedy (seen type)            | Harbinger next-move model |             0.744 | [0.690, 0.797] |               0.860 |
| 70%            | greedy (seen type)            | Stay near last host       |             0.527 | [0.474, 0.579] |               0.860 |
| 70%            | random (unseen)               | Harbinger next-move model |             0.156 | [0.138, 0.173] |               0.986 |
| 70%            | random (unseen)               | Stay near last host       |             0.139 | [0.122, 0.155] |               0.986 |
| 70%            | PPO-trained attacker (unseen) | Harbinger next-move model |             0.828 | [0.763, 0.881] |               0.947 |
| 70%            | PPO-trained attacker (unseen) | Stay near last host       |             0.607 | [0.555, 0.658] |               0.947 |
| 50%            | planner (seen type)           | Harbinger next-move model |             0.824 | [0.789, 0.855] |               0.840 |
| 50%            | planner (seen type)           | Stay near last host       |             0.540 | [0.489, 0.595] |               0.840 |
| 50%            | greedy (seen type)            | Harbinger next-move model |             0.671 | [0.606, 0.736] |               0.770 |
| 50%            | greedy (seen type)            | Stay near last host       |             0.466 | [0.402, 0.528] |               0.770 |
| 50%            | random (unseen)               | Harbinger next-move model |             0.147 | [0.131, 0.163] |               0.979 |
| 50%            | random (unseen)               | Stay near last host       |             0.147 | [0.130, 0.164] |               0.979 |
| 50%            | PPO-trained attacker (unseen) | Harbinger next-move model |             0.805 | [0.737, 0.862] |               0.937 |
| 50%            | PPO-trained attacker (unseen) | Stay near last host       |             0.579 | [0.524, 0.630] |               0.937 |
| 30%            | planner (seen type)           | Harbinger next-move model |             0.753 | [0.712, 0.792] |               0.788 |
| 30%            | planner (seen type)           | Stay near last host       |             0.459 | [0.399, 0.517] |               0.788 |
| 30%            | greedy (seen type)            | Harbinger next-move model |             0.589 | [0.515, 0.658] |               0.677 |
| 30%            | greedy (seen type)            | Stay near last host       |             0.386 | [0.318, 0.452] |               0.677 |
| 30%            | random (unseen)               | Harbinger next-move model |             0.149 | [0.134, 0.166] |               0.969 |
| 30%            | random (unseen)               | Stay near last host       |             0.140 | [0.125, 0.155] |               0.969 |
| 30%            | PPO-trained attacker (unseen) | Harbinger next-move model |             0.768 | [0.700, 0.826] |               0.929 |
| 30%            | PPO-trained attacker (unseen) | Stay near last host       |             0.539 | [0.488, 0.589] |               0.929 |

## Most important features (share of gain)

|                   |   share |
|:------------------|--------:|
| retry_same_action |   0.342 |
| a0                |   0.132 |
| same_host_as_last |   0.087 |
| attempts_on_host  |   0.069 |
| last_exploit      |   0.060 |
| a1                |   0.049 |
| a15               |   0.045 |
| a9                |   0.041 |
| a7                |   0.039 |
| a11               |   0.021 |
