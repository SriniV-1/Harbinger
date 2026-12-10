# Backtest: where will the next security fix land?

Projects: 24 · evaluation cutoffs: 19 (2022-01-01 to 2026-07-01) · horizon: 90 days · file-forecasts scored: 249,123 · files that got a security fix: 518

## Overall

|                          |   brier |   avg_precision |   recall_top1pct |   recall_top5pct |   positives |       files |
|:-------------------------|--------:|----------------:|-----------------:|-----------------:|------------:|------------:|
| Foresight model          |  0.0020 |          0.0617 |           0.1313 |           0.3089 |    518.0000 | 249123.0000 |
| Baseline: past fix count |  0.0021 |          0.0341 |           0.1351 |           0.3108 |    518.0000 | 249123.0000 |
| Baseline: recent churn   |  0.0021 |          0.0213 |           0.1351 |           0.3417 |    518.0000 | 249123.0000 |

Foresight had the best Brier score on 13/19 cutoffs and the best top-1% recall on 2/19.

Labels are OSS-Fuzz security bugs (mostly memory-safety) with a fix commit on the default branch. The feature set was chosen after comparing a small number of variants on these same cutoffs, so treat these numbers as optimistic; the sealed weekly forecasts are the unbiased test.

## Calibration (Foresight model, deciles)

|   bin |   mean_forecast |   observed_rate |          n |
|------:|----------------:|----------------:|-----------:|
|     0 |          0.0000 |          0.0021 | 24913.0000 |
|     1 |          0.0001 |          0.0000 | 24912.0000 |
|     2 |          0.0001 |          0.0001 | 24912.0000 |
|     3 |          0.0001 |          0.0001 | 24912.0000 |
|     4 |          0.0002 |          0.0002 | 24913.0000 |
|     5 |          0.0002 |          0.0004 | 24912.0000 |
|     6 |          0.0004 |          0.0006 | 24912.0000 |
|     7 |          0.0006 |          0.0013 | 24912.0000 |
|     8 |          0.0013 |          0.0028 | 24912.0000 |
|     9 |          0.0156 |          0.0132 | 24913.0000 |

## Most important features

|                     |   share of gain |
|:--------------------|----------------:|
| proj_sec_365        |           0.154 |
| proj_files          |           0.144 |
| dir_sec_decay       |           0.109 |
| proj_commits_365    |           0.074 |
| pct_sec_decay       |           0.057 |
| age_days            |           0.056 |
| sec_decay           |           0.054 |
| n_commits_365       |           0.053 |
| days_since_last     |           0.046 |
| pct_days_since_last |           0.038 |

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
