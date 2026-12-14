# Stronger attacker vs live defense: curriculum training

A fresh PPO attacker practises 6,144 intrusions against 3 forecaster-moved tripwires whose firing probability rises by stage (0% -> 10% -> 25% -> 50%), so it can first learn to win, then learn to win quietly. After each stage it is scored at 50% firing on 15 held-out networks x 8 intrusions (defender sees 50% of actions). 'retraining' refits the forecaster after every stage on intrusions by the current attacker. Means over seeds 0 and 1 (120 intrusions per seed per row, so +/- ~8 pts per seed).

| defender   |   episodes |   stage_p_trigger |   caught |   attacker_won |
|:-----------|-----------:|------------------:|---------:|---------------:|
| fixed      |          0 |           nan     |    0.688 |          0.058 |
| fixed      |       1536 |             0.000 |    0.783 |          0.171 |
| fixed      |       3072 |             0.100 |    0.775 |          0.188 |
| fixed      |       4608 |             0.250 |    0.767 |          0.179 |
| fixed      |       6144 |             0.500 |    0.767 |          0.175 |
| retraining |          0 |           nan     |    0.688 |          0.058 |
| retraining |       1536 |             0.000 |    0.800 |          0.154 |
| retraining |       3072 |             0.100 |    0.783 |          0.167 |
| retraining |       4608 |             0.250 |    0.738 |          0.121 |
| retraining |       6144 |             0.500 |    0.758 |          0.121 |

Per seed:

| defender   |   seed |   stage_p_trigger |   episodes |   caught |   attacker_won |
|:-----------|-------:|------------------:|-----------:|---------:|---------------:|
| fixed      |      0 |           nan     |          0 |    0.683 |          0.067 |
| fixed      |      0 |             0.000 |       1536 |    0.800 |          0.175 |
| fixed      |      0 |             0.100 |       3072 |    0.808 |          0.142 |
| fixed      |      0 |             0.250 |       4608 |    0.767 |          0.175 |
| fixed      |      0 |             0.500 |       6144 |    0.808 |          0.150 |
| fixed      |      1 |           nan     |          0 |    0.692 |          0.050 |
| fixed      |      1 |             0.000 |       1536 |    0.767 |          0.167 |
| fixed      |      1 |             0.100 |       3072 |    0.742 |          0.233 |
| fixed      |      1 |             0.250 |       4608 |    0.767 |          0.183 |
| fixed      |      1 |             0.500 |       6144 |    0.725 |          0.200 |
| retraining |      0 |           nan     |          0 |    0.683 |          0.067 |
| retraining |      0 |             0.000 |       1536 |    0.808 |          0.158 |
| retraining |      0 |             0.100 |       3072 |    0.800 |          0.158 |
| retraining |      0 |             0.250 |       4608 |    0.717 |          0.125 |
| retraining |      0 |             0.500 |       6144 |    0.767 |          0.150 |
| retraining |      1 |           nan     |          0 |    0.692 |          0.050 |
| retraining |      1 |             0.000 |       1536 |    0.792 |          0.150 |
| retraining |      1 |             0.100 |       3072 |    0.767 |          0.175 |
| retraining |      1 |             0.250 |       4608 |    0.758 |          0.117 |
| retraining |      1 |             0.500 |       6144 |    0.750 |          0.092 |
