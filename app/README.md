# Harbinger app

Static site, no build step and no external requests. Run it locally:

    python -m http.server 8000 -d app    # then open http://localhost:8000

Views (the top 5 of the build plan):
- **Time Machine** (live): pick a past forecast date, press *Reveal the future*, and watch every function that
  crashed under fuzzing or got a security fix in the next 90 days land at the rank Harbinger gave it beforehand.
  Switch to the baselines to compare. Data: `scripts/export_time_machine.py` from the walk-forward backtest
  (`scripts/run_crash_backtest.py --save-preds`); its top-1% counts match the published recall exactly.
- Experiment Lab, The Wrong Answer, Ledger: next.
