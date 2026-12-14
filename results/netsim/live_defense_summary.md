# Live defense: tripwires moved one step ahead vs static decoys

20 held-out networks x 10 intrusions per attacker. Live defenses see 50% of attacker actions, re-arm `budget` tripwires after each one they see, and a tripwire fires with probability 50% when touched. Static Stackelberg decoys are placed before the attack against planner+greedy and always fire when touched. The forecaster was trained on planner+greedy only.

|   budget | attacker             | defense                    |   caught | 95% CI         |   attacker won |
|---------:|:---------------------|:---------------------------|---------:|:---------------|---------------:|
|        1 | planner (seen type)  | Static: Stackelberg decoys |    0.210 | [0.154, 0.266] |          0.700 |
|        1 | planner (seen type)  | Live: Harbinger forecaster |    0.735 | [0.674, 0.796] |          0.230 |
|        1 | planner (seen type)  | Live: stay near last host  |    0.490 | [0.421, 0.559] |          0.460 |
|        1 | planner (seen type)  | Live: random hosts         |    0.150 | [0.101, 0.199] |          0.790 |
|        1 | PPO-trained (unseen) | Static: Stackelberg decoys |    0.010 | [0.000, 0.024] |          0.720 |
|        1 | PPO-trained (unseen) | Live: Harbinger forecaster |    0.690 | [0.626, 0.754] |          0.265 |
|        1 | PPO-trained (unseen) | Live: stay near last host  |    0.630 | [0.563, 0.697] |          0.310 |
|        1 | PPO-trained (unseen) | Live: random hosts         |    0.240 | [0.181, 0.299] |          0.605 |
|        1 | random (unseen)      | Static: Stackelberg decoys |    0.140 | [0.092, 0.188] |          0.185 |
|        1 | random (unseen)      | Live: Harbinger forecaster |    0.425 | [0.356, 0.494] |          0.090 |
|        1 | random (unseen)      | Live: stay near last host  |    0.430 | [0.361, 0.499] |          0.095 |
|        1 | random (unseen)      | Live: random hosts         |    0.415 | [0.347, 0.483] |          0.110 |
|        3 | planner (seen type)  | Static: Stackelberg decoys |    0.545 | [0.476, 0.614] |          0.395 |
|        3 | planner (seen type)  | Live: Harbinger forecaster |    0.885 | [0.841, 0.929] |          0.090 |
|        3 | planner (seen type)  | Live: stay near last host  |    0.600 | [0.532, 0.668] |          0.360 |
|        3 | planner (seen type)  | Live: random hosts         |    0.350 | [0.284, 0.416] |          0.605 |
|        3 | PPO-trained (unseen) | Static: Stackelberg decoys |    0.035 | [0.010, 0.060] |          0.705 |
|        3 | PPO-trained (unseen) | Live: Harbinger forecaster |    0.840 | [0.789, 0.891] |          0.130 |
|        3 | PPO-trained (unseen) | Live: stay near last host  |    0.680 | [0.615, 0.745] |          0.265 |
|        3 | PPO-trained (unseen) | Live: random hosts         |    0.480 | [0.411, 0.549] |          0.420 |
|        3 | random (unseen)      | Static: Stackelberg decoys |    0.370 | [0.303, 0.437] |          0.110 |
|        3 | random (unseen)      | Live: Harbinger forecaster |    0.720 | [0.658, 0.782] |          0.045 |
|        3 | random (unseen)      | Live: stay near last host  |    0.700 | [0.636, 0.764] |          0.045 |
|        3 | random (unseen)      | Live: random hosts         |    0.690 | [0.626, 0.754] |          0.045 |
