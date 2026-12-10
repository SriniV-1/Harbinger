# Backtest: where will the next security fix land?

Projects: 24 · evaluation cutoffs: 19 (2022-01-01 to 2026-07-01) · horizon: 90 days · file-forecasts scored: 275,026 · files that got a security fix: 533

## Overall

|                          |   brier |   avg_precision |   recall_top1pct |   recall_top5pct |   positives |       files |
|:-------------------------|--------:|----------------:|-----------------:|-----------------:|------------:|------------:|
| Foresight model          |  0.0019 |          0.0579 |           0.1520 |           0.3508 |    533.0000 | 275026.0000 |
| Baseline: past fix count |  0.0019 |          0.0329 |           0.1332 |           0.3208 |    533.0000 | 275026.0000 |
| Baseline: recent churn   |  0.0019 |          0.0210 |           0.1445 |           0.3546 |    533.0000 | 275026.0000 |

Foresight had the best Brier score on 12/19 cutoffs and the best top-1% recall on 8/19.

Labels are OSS-Fuzz security bugs (mostly memory-safety) with a fix commit on the default branch. The feature set was chosen after comparing a small number of variants on these same cutoffs, so treat these numbers as optimistic; the sealed weekly forecasts are the unbiased test.

## Calibration (Foresight model, deciles)

|   bin |   mean_forecast |   observed_rate |          n |
|------:|----------------:|----------------:|-----------:|
|     0 |          0.0000 |          0.0017 | 27503.0000 |
|     1 |          0.0001 |          0.0004 | 27503.0000 |
|     2 |          0.0001 |          0.0001 | 27502.0000 |
|     3 |          0.0001 |          0.0000 | 27503.0000 |
|     4 |          0.0002 |          0.0003 | 27502.0000 |
|     5 |          0.0002 |          0.0003 | 27503.0000 |
|     6 |          0.0003 |          0.0006 | 27502.0000 |
|     7 |          0.0006 |          0.0011 | 27503.0000 |
|     8 |          0.0012 |          0.0021 | 27502.0000 |
|     9 |          0.0147 |          0.0129 | 27503.0000 |

## Most important features

|                  |   share of gain |
|:-----------------|----------------:|
| proj_sec_365     |           0.168 |
| proj_files       |           0.131 |
| dir_sec_decay    |           0.122 |
| proj_commits_365 |           0.064 |
| age_days         |           0.050 |
| pct_sec_decay    |           0.050 |
| days_since_last  |           0.047 |
| n_commits_365    |           0.046 |
| sec_decay        |           0.042 |
| pct_age_days     |           0.038 |

## Data coverage

| project                           |   osv_fixes |   fixes_on_main_branch |   commits |
|:----------------------------------|------------:|-----------------------:|----------:|
| ntop/nDPI                         |         134 |                    101 |      5559 |
| harfbuzz/harfbuzz                 |          93 |                     86 |     22116 |
| seladb/PcapPlusPlus               |          49 |                     36 |      2525 |
| OpenSC/OpenSC                     |          73 |                     65 |     11253 |
| fluent/fluent-bit                 |          91 |                     51 |     15132 |
| mruby/mruby                       |          55 |                     48 |     16301 |
| LibreDWG/libredwg                 |          56 |                     46 |      8822 |
| Blosc/c-blosc2                    |          45 |                     34 |      3957 |
| cisco/openh264                    |          26 |                     17 |      3210 |
| openthread/openthread             |          40 |                     39 |     10541 |
| AcademySoftwareFoundation/openexr |          58 |                     37 |      3233 |
| assimp/assimp                     |          40 |                     27 |      8716 |
| radare/radare2                    |          32 |                     32 |     39814 |
| unicorn-engine/unicorn            |          19 |                     14 |      2730 |
| libjxl/libjxl                     |          30 |                     26 |      3492 |
| mm2/Little-CMS                    |          19 |                     18 |      1204 |
| curl/curl                         |          23 |                     19 |     40733 |
| bellard/quickjs                   |          19 |                     16 |       633 |
| wolfssl/wolfssl                   |          23 |                      3 |     26325 |
| gpac/gpac                         |          26 |                     25 |     18990 |
| VirusTotal/yara                   |          23 |                     22 |      3079 |
| file/file                         |          30 |                     24 |      5208 |
| samtools/htslib                   |          31 |                     25 |      3551 |
| espeak-ng/espeak-ng               |          21 |                     10 |      5466 |
