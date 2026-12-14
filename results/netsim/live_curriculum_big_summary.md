# Retraining the forecaster during an arms race: 4 seeds, 480 intrusions per point

Same protocol as live_curriculum_summary.md (curriculum attacker, 6,144 practice intrusions, 3 tripwires, defender sees 50%, tripwires fire 50%), with 30 held-out networks x 16 intrusions per evaluation and seeds 0-3.

| defender   |   episodes |   stage_p_trigger |   caught |   caught_sd |   attacker_won |   won_sd |
|:-----------|-----------:|------------------:|---------:|------------:|---------------:|---------:|
| fixed      |          0 |           nan     |    0.679 |       0.009 |          0.032 |    0.010 |
| fixed      |       1536 |             0.000 |    0.834 |       0.008 |          0.115 |    0.005 |
| fixed      |       3072 |             0.100 |    0.814 |       0.030 |          0.129 |    0.031 |
| fixed      |       4608 |             0.250 |    0.826 |       0.014 |          0.133 |    0.015 |
| fixed      |       6144 |             0.500 |    0.752 |       0.094 |          0.123 |    0.018 |
| retraining |          0 |           nan     |    0.679 |       0.009 |          0.032 |    0.010 |
| retraining |       1536 |             0.000 |    0.848 |       0.009 |          0.106 |    0.007 |
| retraining |       3072 |             0.100 |    0.851 |       0.013 |          0.116 |    0.011 |
| retraining |       4608 |             0.250 |    0.821 |       0.067 |          0.088 |    0.008 |
| retraining |       6144 |             0.500 |    0.785 |       0.055 |          0.107 |    0.036 |

## End of training, retraining minus fixed

| | per-seed differences | pooled difference (95% CI, 1,920 intrusions per arm) |
|---|---|---|
| caught | -0.037, +0.000, +0.058, +0.115 | +0.034 [+0.007, +0.061] |
| attacker won | +0.000, -0.073, -0.033, +0.044 | -0.016 [-0.036, +0.005] |
