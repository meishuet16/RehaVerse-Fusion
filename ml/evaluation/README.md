# ml/evaluation (P2)

| Module | Version | Purpose |
|---|---|---|
| `predictions.py` | `eval-v1` | Fail-closed loading and matching of out-of-fold prediction sets (same task, fingerprint, split hash, recordings, folds and targets) |
| `bootstrap.py` | | Subject-cluster bootstrap: 2,000 replicates, seed 20261212, 95% percentile; paired draws |
| `regression.py` | `regmetrics-v1` | KIMORE: recording-weighted MAE in cTS units (primary), RMSE, residuals, per-fold MAE, paired MAE differences |
| `classification.py` | `clsmetrics-v1` | UI-PRMD: macro-F1, per-class recall, confusion matrix, explicit zero-division policy |
| `analysis.py` | | Task dispatch, fold variability and factual findings (no significance claims) |
| `publish.py` | `publish-v1` | Permission-gated aggregate publication, privacy scan and validator |

CLI: `python scripts/p2_evaluate.py {evaluate,publish,validate}`. Every executed run is
reported, including a CNN that does not beat the baseline. No real results exist yet; see
`docs/experiments/p2/P2_BENCHMARK_REPORT.md`.
