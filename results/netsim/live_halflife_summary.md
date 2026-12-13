# Live-defense half-life

3 tripwires re-armed after each observed action (defender sees 50% of actions, tripwire fires 50% of the time). A fresh PPO attacker practices against it; catch rate on 15 held-out networks x 8 intrusions at each practice budget (seeds [0, 1]). Compare with static decoys in halflife_summary.md.

| defense                   |   episodes |   caught |   caught_sd |   attacker_won |
|:--------------------------|-----------:|---------:|------------:|---------------:|
| live: forecaster          |          0 |    0.688 |       0.006 |          0.058 |
| live: forecaster          |         48 |    0.667 |       0.024 |          0.067 |
| live: forecaster          |         96 |    0.675 |       0.035 |          0.062 |
| live: forecaster          |        192 |    0.679 |       0.018 |          0.042 |
| live: forecaster          |        480 |    0.679 |       0.018 |          0.017 |
| live: forecaster          |        960 |    0.675 |       0.059 |          0.042 |
| live: forecaster          |       1920 |    0.667 |       0.000 |          0.062 |
| live: stay near last host |          0 |    0.654 |       0.053 |          0.067 |
| live: stay near last host |         48 |    0.642 |       0.024 |          0.067 |
| live: stay near last host |         96 |    0.688 |       0.006 |          0.075 |
| live: stay near last host |        192 |    0.637 |       0.041 |          0.075 |
| live: stay near last host |        480 |    0.633 |       0.071 |          0.104 |
| live: stay near last host |        960 |    0.633 |       0.000 |          0.175 |
| live: stay near last host |       1920 |    0.537 |       0.006 |          0.346 |

Half-life (practice attacks until the catch rate halves), per seed:

- live: forecaster: inf, inf
- live: stay near last host: inf, inf
