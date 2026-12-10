# Attacker vs defender self-play

Budget 3 decoys; 40 training and 15 held-out networks; PPO attacker, 60 iterations x 24 episodes per round.
Round r: the defender places decoys against the attackers known after round r-1 (round 0: scripted only), then the learned attacker trains against those decoys.

|   round | attacker   | decoys      |   attacker_won |   caught |
|--------:|:-----------|:------------|---------------:|---------:|
|       0 | planner    | stackelberg |          0.428 |    0.556 |
|       0 | planner    | random      |          0.900 |    0.017 |
|       0 | planner    | none        |          0.917 |    0.000 |
|       0 | greedy     | stackelberg |          0.411 |    0.556 |
|       0 | greedy     | random      |          0.883 |    0.033 |
|       0 | greedy     | none        |          0.911 |    0.000 |
|       0 | learned    | stackelberg |          0.811 |    0.006 |
|       0 | learned    | random      |          0.606 |    0.328 |
|       0 | learned    | none        |          0.833 |    0.000 |
|       1 | planner    | stackelberg |          0.439 |    0.528 |
|       1 | planner    | random      |          0.894 |    0.017 |
|       1 | planner    | none        |          0.911 |    0.000 |
|       1 | greedy     | stackelberg |          0.422 |    0.533 |
|       1 | greedy     | random      |          0.889 |    0.033 |
|       1 | greedy     | none        |          0.911 |    0.000 |
|       1 | learned    | stackelberg |          0.878 |    0.000 |
|       1 | learned    | random      |          0.883 |    0.011 |
|       1 | learned    | none        |          0.894 |    0.000 |
|       2 | planner    | stackelberg |          0.356 |    0.611 |
|       2 | planner    | random      |          0.889 |    0.017 |
|       2 | planner    | none        |          0.906 |    0.000 |
|       2 | greedy     | stackelberg |          0.389 |    0.567 |
|       2 | greedy     | random      |          0.883 |    0.039 |
|       2 | greedy     | none        |          0.911 |    0.000 |
|       2 | learned    | stackelberg |          0.867 |    0.000 |
|       2 | learned    | random      |          0.761 |    0.139 |
|       2 | learned    | none        |          0.878 |    0.000 |
