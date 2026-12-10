# Attacker vs defender self-play

Budget 3 decoys; 40 training and 15 held-out networks; PPO attacker, 60 iterations x 24 episodes per round. Decoys: realistic (no obvious tells).
Round r: the defender places decoys against the attackers known after round r-1 (round 0: scripted only), then the learned attacker trains against those decoys.

|   round | attacker   | decoys      |   attacker_won |   caught |
|--------:|:-----------|:------------|---------------:|---------:|
|       0 | planner    | stackelberg |          0.344 |    0.628 |
|       0 | planner    | random      |          0.850 |    0.067 |
|       0 | planner    | none        |          0.917 |    0.000 |
|       0 | greedy     | stackelberg |          0.306 |    0.656 |
|       0 | greedy     | random      |          0.828 |    0.100 |
|       0 | greedy     | none        |          0.911 |    0.000 |
|       0 | learned    | stackelberg |          0.567 |    0.283 |
|       0 | learned    | random      |          0.594 |    0.189 |
|       0 | learned    | none        |          0.722 |    0.000 |
|       1 | planner    | stackelberg |          0.394 |    0.561 |
|       1 | planner    | random      |          0.844 |    0.072 |
|       1 | planner    | none        |          0.911 |    0.000 |
|       1 | greedy     | stackelberg |          0.444 |    0.517 |
|       1 | greedy     | random      |          0.822 |    0.106 |
|       1 | greedy     | none        |          0.911 |    0.000 |
|       1 | learned    | stackelberg |          0.789 |    0.078 |
|       1 | learned    | random      |          0.789 |    0.083 |
|       1 | learned    | none        |          0.850 |    0.000 |
|       2 | planner    | stackelberg |          0.322 |    0.633 |
|       2 | planner    | random      |          0.844 |    0.072 |
|       2 | planner    | none        |          0.906 |    0.000 |
|       2 | greedy     | stackelberg |          0.394 |    0.572 |
|       2 | greedy     | random      |          0.822 |    0.106 |
|       2 | greedy     | none        |          0.911 |    0.000 |
|       2 | learned    | stackelberg |          0.789 |    0.061 |
|       2 | learned    | random      |          0.800 |    0.028 |
|       2 | learned    | none        |          0.817 |    0.000 |
