# Co-evolution: learning attacker vs learning defender

4 generations, budget 3, realistic decoys, 15 held-out networks.

## Catch rate in the final generation (rows: defender, columns: attacker)

| defender    |   greedy |   learned |   planner |
|:------------|---------:|----------:|----------:|
| learned     |    0.580 |     0.000 |     0.560 |
| none        |    0.000 |     0.000 |     0.000 |
| random      |    0.087 |     0.000 |     0.073 |
| stackelberg |    0.580 |     0.000 |     0.593 |

## All generations

|   generation | defender    | attacker   |   caught |   attacker_won |
|-------------:|:------------|:-----------|---------:|---------------:|
|            0 | learned     | learned    |    0.340 |          0.447 |
|            0 | learned     | planner    |    0.500 |          0.480 |
|            0 | learned     | greedy     |    0.493 |          0.447 |
|            0 | stackelberg | learned    |    0.273 |          0.500 |
|            0 | stackelberg | planner    |    0.547 |          0.400 |
|            0 | stackelberg | greedy     |    0.700 |          0.267 |
|            0 | random      | learned    |    0.133 |          0.613 |
|            0 | random      | planner    |    0.133 |          0.807 |
|            0 | random      | greedy     |    0.167 |          0.753 |
|            0 | none        | learned    |    0.000 |          0.720 |
|            0 | none        | planner    |    0.000 |          0.880 |
|            0 | none        | greedy     |    0.000 |          0.927 |
|            1 | learned     | learned    |    0.280 |          0.593 |
|            1 | learned     | planner    |    0.520 |          0.440 |
|            1 | learned     | greedy     |    0.487 |          0.393 |
|            1 | stackelberg | learned    |    0.227 |          0.647 |
|            1 | stackelberg | planner    |    0.553 |          0.407 |
|            1 | stackelberg | greedy     |    0.653 |          0.307 |
|            1 | random      | learned    |    0.080 |          0.707 |
|            1 | random      | planner    |    0.113 |          0.820 |
|            1 | random      | greedy     |    0.173 |          0.740 |
|            1 | none        | learned    |    0.000 |          0.800 |
|            1 | none        | planner    |    0.000 |          0.940 |
|            1 | none        | greedy     |    0.000 |          0.860 |
|            2 | learned     | learned    |    0.060 |          0.753 |
|            2 | learned     | planner    |    0.480 |          0.473 |
|            2 | learned     | greedy     |    0.460 |          0.460 |
|            2 | stackelberg | learned    |    0.033 |          0.820 |
|            2 | stackelberg | planner    |    0.620 |          0.353 |
|            2 | stackelberg | greedy     |    0.653 |          0.307 |
|            2 | random      | learned    |    0.013 |          0.827 |
|            2 | random      | planner    |    0.100 |          0.827 |
|            2 | random      | greedy     |    0.133 |          0.760 |
|            2 | none        | learned    |    0.000 |          0.847 |
|            2 | none        | planner    |    0.000 |          0.927 |
|            2 | none        | greedy     |    0.000 |          0.833 |
|            3 | learned     | learned    |    0.000 |          0.847 |
|            3 | learned     | planner    |    0.560 |          0.373 |
|            3 | learned     | greedy     |    0.580 |          0.380 |
|            3 | stackelberg | learned    |    0.000 |          0.867 |
|            3 | stackelberg | planner    |    0.593 |          0.373 |
|            3 | stackelberg | greedy     |    0.580 |          0.353 |
|            3 | random      | learned    |    0.000 |          0.833 |
|            3 | random      | planner    |    0.073 |          0.827 |
|            3 | random      | greedy     |    0.087 |          0.780 |
|            3 | none        | learned    |    0.000 |          0.867 |
|            3 | none        | planner    |    0.000 |          0.960 |
|            3 | none        | greedy     |    0.000 |          0.920 |
