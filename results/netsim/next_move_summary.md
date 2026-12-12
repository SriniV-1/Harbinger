# Next-move forecaster: which action and which host does the attacker touch next?

Trained on 40 networks x planner+greedy attackers x 10 intrusions; tested on 20 new networks. Random and PPO-trained attackers never appear in training.

Assumes the defender sees the attacker's actions (upper bound; real telemetry is partial).

| attacker                      | forecaster                 |   next action top-1 |   next action top-3 |   next host top-1 |   next host top-3 |   decisions |   avg legal actions |   avg hosts |
|:------------------------------|:---------------------------|--------------------:|--------------------:|------------------:|------------------:|------------:|--------------------:|------------:|
| planner (seen type)           | Foresight next-move model  |               0.872 |               0.974 |             0.875 |             0.978 |        1159 |              76.695 |      36.635 |
| planner (seen type)           | Greedy attacker's own rule |               0.286 |               0.824 |             0.284 |             0.824 |        1159 |              76.695 |      36.635 |
| planner (seen type)           | Stay near last host        |               0.301 |               0.619 |             0.657 |             0.696 |        1159 |              76.695 |      36.635 |
| planner (seen type)           | Uniform guess              |               0.016 |               0.046 |             0.047 |             0.130 |        1159 |              76.695 |      36.635 |
| greedy (seen type)            | Foresight next-move model  |               0.808 |               0.850 |             0.814 |             0.866 |        1862 |              90.781 |      36.271 |
| greedy (seen type)            | Greedy attacker's own rule |               0.784 |               0.852 |             0.790 |             0.863 |        1862 |              90.781 |      36.271 |
| greedy (seen type)            | Stay near last host        |               0.334 |               0.550 |             0.593 |             0.635 |        1862 |              90.781 |      36.271 |
| greedy (seen type)            | Uniform guess              |               0.018 |               0.054 |             0.049 |             0.136 |        1862 |              90.781 |      36.271 |
| random (unseen)               | Foresight next-move model  |               0.020 |               0.056 |             0.051 |             0.159 |        5875 |              70.050 |      34.386 |
| random (unseen)               | Greedy attacker's own rule |               0.012 |               0.045 |             0.017 |             0.112 |        5875 |              70.050 |      34.386 |
| random (unseen)               | Stay near last host        |               0.019 |               0.055 |             0.053 |             0.149 |        5875 |              70.050 |      34.386 |
| random (unseen)               | Uniform guess              |               0.018 |               0.053 |             0.052 |             0.145 |        5875 |              70.050 |      34.386 |
| PPO-trained attacker (unseen) | Foresight next-move model  |               0.442 |               0.711 |             0.607 |             0.861 |        2486 |              70.862 |      35.809 |
| PPO-trained attacker (unseen) | Greedy attacker's own rule |               0.028 |               0.493 |             0.029 |             0.512 |        2486 |              70.862 |      35.809 |
| PPO-trained attacker (unseen) | Stay near last host        |               0.195 |               0.518 |             0.597 |             0.634 |        2486 |              70.862 |      35.809 |
| PPO-trained attacker (unseen) | Uniform guess              |               0.016 |               0.050 |             0.050 |             0.161 |        2486 |              70.862 |      35.809 |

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
