# Deception half-life

Realistic decoys, budget 3. A fresh PPO attacker practices against defended networks; catch rate measured on 15 held-out networks at each practice budget (seeds [0, 1, 2]).

| strategy    |   episodes |   caught |   caught_sd |   attacker_won |
|:------------|-----------:|---------:|------------:|---------------:|
| random      |          0 |    0.206 |       0.005 |          0.167 |
| random      |         48 |    0.206 |       0.025 |          0.156 |
| random      |         96 |    0.219 |       0.055 |          0.169 |
| random      |        192 |    0.222 |       0.034 |          0.239 |
| random      |        480 |    0.192 |       0.043 |          0.456 |
| random      |        960 |    0.136 |       0.059 |          0.608 |
| random      |       1920 |    0.086 |       0.084 |          0.756 |
| stackelberg |          0 |    0.333 |       0.014 |          0.114 |
| stackelberg |         48 |    0.300 |       0.029 |          0.128 |
| stackelberg |         96 |    0.303 |       0.072 |          0.119 |
| stackelberg |        192 |    0.275 |       0.094 |          0.169 |
| stackelberg |        480 |    0.194 |       0.085 |          0.303 |
| stackelberg |        960 |    0.069 |       0.064 |          0.589 |
| stackelberg |       1920 |    0.050 |       0.055 |          0.781 |

Half-life (practice attacks until the catch rate halves), per seed:

- stackelberg: 816, 459, 388
- random: 1680, 829, inf
