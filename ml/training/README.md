# ml/training (P2)

`run_baselines.py` (`runner-v1`) runs the baseline models over the frozen outer folds. Run it
from `ml/`:

```bash
python scripts/p2_dataset.py make-folds --dataset uiprmd        # freeze the split first
python training/run_baselines.py --task uiprmd --permission-id <ID from provenance record>
python training/run_baselines.py --task synthetic               # development-only smoke
```

| Task | Models (`configs/baselines_v1.json`) | Inputs |
|---|---|---|
| KIMORE cTS | `train_fold_mean`, `ridge` | training labels only; `feat-v1` vector |
| UI-PRMD m07 | `majority_class`, `logreg` | training labels only; `feat-v1` vector |

Each run writes an immutable `ml/artifacts/<run_id>/` (git-ignored) containing:

- `run_config.json`: dataset fingerprint, inclusion spec, split id and hash, versions, the
  feature schema, the commit plus an `ml/` source hash and dirty flag, and the command.
- `<model>/manifest.json`: validated by `common/manifest.py`.
- `<model>/predictions.csv`: per-recording out-of-fold predictions with true targets. **Local
  only.**
- `<model>/tuning.json` and `run.log`.

A model's run is `COMPLETED` only if every fold finished with exactly one finite prediction per
eligible recording. Otherwise it is `FAILED` and no predictions file is written. Real tasks are
refused without a non-`pending` permission ID and need a frozen split. No metrics are computed
here; aggregate evidence is produced in Phase 04.

## CNN (`run_cnn.py`, `cnn-runner-v1`; full environment only)

```bash
python training/run_cnn.py --task uiprmd --permission-id <ID>                 # all 5 folds
python training/run_cnn.py --task uiprmd --permission-id <ID> --folds fold0   # one fold
python training/run_cnn.py --task uiprmd --permission-id <ID> --resume <RUN_ID>
python -m pytest -m torch                                                     # neural tests
```

The settings are fixed in `configs/cnn_v1.json` and are the same for every fold. Each fold:

- holds out about 20% of the **outer-training** subjects for validation;
- fits the channel and target scalers on the inner-training recordings;
- trains with AdamW (weight decay 1e-3) for at most 100 epochs, stopping after 15 epochs
  without improvement;
- restores the best checkpoint and predicts the outer test fold once, with seed
  `config.seed + fold number`.

The model is not retrained on the full outer-training fold after early stopping.

Checkpoints (`best.pt`) stay under the ignored `ml/artifacts/` and load only from inside their
run directory, with `weights_only=True`. CI installs no PyTorch, so `tests/test_cnn.py` is
reported as **skipped** there; run it in the full environment.
