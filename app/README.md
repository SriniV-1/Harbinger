# Harbinger app

Static site, no build step and no external requests. Run it locally:

    python -m http.server 8000    # from the repository root, then open http://localhost:8000/app/

Serve the repository root, not app/, so the Ledger view can fetch the sealed files in ../forecasts.

Views (the top 5 of the build plan):
- **Time Machine** (live): pick a past forecast date, press *Reveal the future*, and watch every function that
  crashed under fuzzing or got a security fix in the next 90 days land at the rank Harbinger gave it beforehand.
  Switch to the baselines to compare. Data: `scripts/export_time_machine.py` from the walk-forward backtest
  (`scripts/run_crash_backtest.py --save-preds`); its top-1% counts match the published recall exactly.
- **The Wrong Answer** (live): the same 2.84M forecasts scored on fix sites, crash sites, either, or both.
  Only 9% of failing functions are both, and the leaderboard flips: on fix sites no model beats "past fixes,
  then size"; on crash sites the crash-trained model wins by 14.6 points at top 1%. Data:
  `scripts/export_wrong_answer.py` from `scripts/label_study.py` outputs (paired bootstrap CIs).
- **Ledger** (live): every sealed weekly forecast, with a countdown to its scoring date and a verifier that
  re-hashes the sealed files in the browser (forecast.csv -> manifest -> digest inside the OpenTimestamps proof)
  and shows the pinned code commit. *Tamper with one number* changes one probability by 0.0001 to show the check
  failing. Index: `scripts/export_ledger.py`, refreshed by the weekly workflow.
- Experiment Lab: next (closed forecaster-fuzzer loop and known-bug rediscovery).
