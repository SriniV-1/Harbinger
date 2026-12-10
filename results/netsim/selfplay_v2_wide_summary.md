# Attacker vs defender self-play

Budget 3 decoys; 40 training and 15 held-out networks; PPO attacker, 60 iterations x 24 episodes per round.
Round r: the defender places decoys against the attackers known after round r-1 (round 0: scripted only), then the learned attacker trains against those decoys.

|   round | attacker   | decoys      |   attacker_won |   caught |
|--------:|:-----------|:------------|---------------:|---------:|
|       0 | planner    | stackelberg |          0.539 |    0.433 |
|       0 | planner    | random      |          0.900 |    0.017 |
|       0 | planner    | none        |          0.917 |    0.000 |
|       0 | greedy     | stackelberg |          0.356 |    0.639 |
|       0 | greedy     | random      |          0.828 |    0.094 |
|       0 | greedy     | none        |          0.911 |    0.000 |
|       0 | learned    | stackelberg |          0.511 |    0.111 |
|       0 | learned    | random      |          0.539 |    0.078 |
|       0 | learned    | none        |          0.550 |    0.000 |
|       1 | planner    | stackelberg |          0.450 |    0.506 |
|       1 | planner    | random      |          0.900 |    0.011 |
|       1 | planner    | none        |          0.911 |    0.000 |
|       1 | greedy     | stackelberg |          0.311 |    0.689 |
|       1 | greedy     | random      |          0.839 |    0.083 |
|       1 | greedy     | none        |          0.911 |    0.000 |
|       1 | learned    | stackelberg |          0.750 |    0.100 |
|       1 | learned    | random      |          0.839 |    0.000 |
|       1 | learned    | none        |          0.833 |    0.000 |
|       2 | planner    | stackelberg |          0.467 |    0.472 |
|       2 | planner    | random      |          0.894 |    0.011 |
|       2 | planner    | none        |          0.906 |    0.000 |
|       2 | greedy     | stackelberg |          0.322 |    0.661 |
|       2 | greedy     | random      |          0.844 |    0.083 |
|       2 | greedy     | none        |          0.911 |    0.000 |
|       2 | learned    | stackelberg |          0.833 |    0.006 |
|       2 | learned    | random      |          0.839 |    0.000 |
|       2 | learned    | none        |          0.839 |    0.000 |
