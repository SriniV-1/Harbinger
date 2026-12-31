# Crash-site results

## Retrospective evaluation

Use the [saved crash-site table](functions/crash_summary.md) for the figures below. The [December 22, 2026 study](functions/crash_tuning.md) identifies the same walk-forward cohort of 19 quarterly cutoffs from January 2022 through July 2026.

Of 2,840,686 function-forecasts, 920 were positive. A function counted as positive if it appeared in the first three crash frames of an OSS-Fuzz vulnerability fixed within 90 days after the cutoff. All rows below use those crash labels, including the model trained on patches.

| Saved table row | Recall at top 1% | Recall at top 5% |
| --- | ---: | ---: |
| Model trained on crash sites | 32.7% | 54.2% |
| Model trained on patch sites | 13.6% | 34.5% |
| Baseline: fix history, then size | 12.9% | 29.3% |

At the 1% cutoff, the table reports a **+19.1 percentage point** difference between the crash-trained and patch-trained models (95% CI +14.4 to +24.1 points). It gives no 1% interval against the history-then-size baseline. The study cautions that resampling project-quarters misses variation across training seeds.

### Which run does each figure describe?

The study attributes the earlier **27.4%** to a single draw of the old model. Its three-seed mean was 27.7%. The **32.7%** above comes from the first row of the saved table. A separate study row also rounds to 32.7% but has 55.0% recall at the 5% cutoff. Matching one rounded metric cannot establish that the runs were identical.

The [archived table](https://github.com/SriniV-1/Harbinger/blob/b2ea9670eeb0d7de5a349effcad64b485896e99c/results/functions/crash_summary.md) is preserved at commit `b2ea9670eeb0d7de5a349effcad64b485896e99c`. The table does not identify the generating code commit, run date or seed. December 22 dates the companion study.

## Prospective file forecasts

The [ledger](../app/data/ledger.json) records forecasts dated December 14, 15, 21 and 28, 2026. Their 90-day windows end on March 14, 15, 21 and 28, 2027, respectively. All four scores are null in this snapshot. None contributes to the retrospective figures above.
