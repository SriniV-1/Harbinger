# Decoy placement vs simulated attackers

30 held-out networks, attackers: BloodHound-style planner and greedy, 30 episodes per attacker per network, random entry points.

|   budget | strategy    |   caught |   caught_se |   attacker_won |    secs |
|---------:|:------------|---------:|------------:|---------------:|--------:|
|        0 | none        |    0.000 |       0.000 |          0.897 | nan     |
|        1 | busiest     |    0.016 |       0.004 |          0.891 |   0.088 |
|        1 | predicted   |    0.044 |       0.020 |          0.862 |   0.206 |
|        1 | random      |    0.024 |       0.011 |          0.887 |   0.089 |
|        1 | stackelberg |    0.221 |       0.020 |          0.698 |   0.781 |
|        2 | busiest     |    0.036 |       0.010 |          0.873 |   0.086 |
|        2 | predicted   |    0.096 |       0.020 |          0.809 |   0.210 |
|        2 | random      |    0.033 |       0.012 |          0.878 |   0.093 |
|        2 | stackelberg |    0.384 |       0.019 |          0.551 |   1.232 |
|        3 | busiest     |    0.058 |       0.011 |          0.853 |   0.088 |
|        3 | predicted   |    0.181 |       0.025 |          0.729 |   0.212 |
|        3 | random      |    0.072 |       0.022 |          0.844 |   0.085 |
|        3 | stackelberg |    0.515 |       0.021 |          0.428 |   1.543 |
|        5 | busiest     |    0.087 |       0.012 |          0.824 |   0.083 |
|        5 | predicted   |    0.379 |       0.027 |          0.541 |   0.193 |
|        5 | random      |    0.129 |       0.028 |          0.793 |   0.082 |
|        5 | stackelberg |    0.739 |       0.020 |          0.229 |   2.033 |

Caveat: the defender plans against the same attacker types it is tested on (fresh networks, entry points and seeds, but known attacker behavior). The adaptive-attacker test, where the attacker is retrained against the placed decoys, is the honest next check.
