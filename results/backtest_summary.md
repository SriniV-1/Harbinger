# Backtest: where will the next security fix land?

Projects: 24 · evaluation cutoffs: 19 (2022-01-01 to 2026-07-01) · horizon: 90 days · file-forecasts scored: 248,960 · files that got a security fix: 464

## Overall

|                                     |   brier |   avg_precision |   recall_top1pct |   recall_top5pct |   positives |       files |
|:------------------------------------|--------:|----------------:|-----------------:|-----------------:|------------:|------------:|
| Harbinger model                     |  0.0018 |          0.0584 |           0.1552 |           0.3944 |    464.0000 | 248960.0000 |
| Experimental: LambdaRank + isotonic |  0.0019 |          0.0293 |           0.1616 |           0.4009 |    464.0000 | 248960.0000 |
| Baseline: past fix count            |  0.0019 |          0.0357 |           0.1595 |           0.3319 |    464.0000 | 248960.0000 |
| Baseline: recent churn              |  0.0018 |          0.0228 |           0.1595 |           0.3858 |    464.0000 | 248960.0000 |

Harbinger had the best Brier score on 11/19 cutoffs and the best top-1% recall on 2/19.

Labels are OSS-Fuzz security bugs (mostly memory-safety) with a fix commit on the default branch. The feature set was chosen after comparing a small number of variants on these same cutoffs, so treat these numbers as optimistic; the sealed weekly forecasts are the unbiased test.

## Calibration (Harbinger model, deciles)

|   bin |   mean_forecast |   observed_rate |          n |
|------:|----------------:|----------------:|-----------:|
|     0 |          0.0000 |          0.0000 | 24896.0000 |
|     1 |          0.0000 |          0.0000 | 24896.0000 |
|     2 |          0.0001 |          0.0002 | 24896.0000 |
|     3 |          0.0001 |          0.0004 | 24896.0000 |
|     4 |          0.0001 |          0.0001 | 24896.0000 |
|     5 |          0.0002 |          0.0002 | 24896.0000 |
|     6 |          0.0003 |          0.0007 | 24896.0000 |
|     7 |          0.0005 |          0.0008 | 24896.0000 |
|     8 |          0.0011 |          0.0026 | 24896.0000 |
|     9 |          0.0139 |          0.0135 | 24896.0000 |

![Calibration plot](calibration.png)

## Per project (top-5% recall within each forecast)

Positives = files that got a security fix in the 90-day window, summed over cutoffs.

| project                           |   positives |   files_per_cutoff |   p_model |   p_fixhist |   p_churn | best      |
|:----------------------------------|------------:|-------------------:|----------:|------------:|----------:|:----------|
| LibreDWG/libredwg                 |          48 |                 91 |     0.354 |       0.396 |     0.292 | p_fixhist |
| ntop/nDPI                         |          46 |                300 |     0.717 |       0.717 |     0.761 | p_churn   |
| OpenSC/OpenSC                     |          43 |                287 |     0.279 |       0.209 |     0.256 | p_model   |
| harfbuzz/harfbuzz                 |          39 |                423 |     0.308 |       0.333 |     0.282 | p_fixhist |
| gpac/gpac                         |          39 |                880 |     0.359 |       0.128 |     0.333 | p_model   |
| seladb/PcapPlusPlus               |          36 |                186 |     0.139 |       0.111 |     0.139 | p_model   |
| AcademySoftwareFoundation/openexr |          26 |                425 |     0.500 |       0.538 |     0.423 | p_fixhist |
| mruby/mruby                       |          25 |                255 |     0.560 |       0.480 |     0.440 | p_model   |
| libjxl/libjxl                     |          22 |                634 |     0.227 |       0.227 |     0.182 | p_model   |
| mm2/Little-CMS                    |          22 |                 80 |     0.273 |       0.136 |     0.409 | p_churn   |
| assimp/assimp                     |          21 |                964 |     0.333 |       0.095 |     0.429 | p_churn   |
| fluent/fluent-bit                 |          21 |               3093 |     0.333 |       0.143 |     0.333 | p_model   |
| samtools/htslib                   |          18 |                125 |     0.333 |       0.333 |     0.389 | p_churn   |
| Blosc/c-blosc2                    |          15 |                402 |     0.867 |       0.667 |     1.000 | p_churn   |
| bellard/quickjs                   |          14 |                 22 |     0.500 |       0.357 |     0.429 | p_model   |
| espeak-ng/espeak-ng               |           6 |                101 |     0.500 |       0.333 |     0.333 | p_model   |
| file/file                         |           6 |                 44 |     0.500 |       0.000 |     0.333 | p_model   |
| curl/curl                         |           6 |                446 |     0.000 |       0.167 |     0.333 | p_churn   |
| openthread/openthread             |           3 |                715 |     0.667 |       1.000 |     0.333 | p_fixhist |
| VirusTotal/yara                   |           3 |                141 |     0.333 |       0.667 |     0.333 | p_fixhist |
| wolfssl/wolfssl                   |           2 |                715 |     0.500 |       0.500 |     0.500 | p_model   |
| cisco/openh264                    |           1 |                239 |     1.000 |       0.000 |     0.000 | p_model   |
| radare/radare2                    |           1 |               1883 |     1.000 |       1.000 |     1.000 | p_model   |
| unicorn-engine/unicorn            |           1 |                639 |     0.000 |       1.000 |     1.000 | p_fixhist |

## Most important features

|                     |   share of gain |
|:--------------------|----------------:|
| proj_files          |           0.150 |
| n_commits_365       |           0.091 |
| sec_decay           |           0.086 |
| pct_sec_decay       |           0.076 |
| proj_commits_365    |           0.067 |
| dir_sec_decay       |           0.059 |
| days_since_last     |           0.049 |
| age_days            |           0.043 |
| proj_sec_365        |           0.043 |
| pct_days_since_last |           0.042 |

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
