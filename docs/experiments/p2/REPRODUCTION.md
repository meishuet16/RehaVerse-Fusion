# Reproducing P2 v0.2

**Phase C update, 18 December 2026.** [Raw m07 fallback and reproduction](PHASE_C.md)
supersedes earlier modelling restrictions for the pinned A5 snapshot only. Local training
used m07-pddl-raw-v1 under the documented PDDL basis. KIMORE and publication remain blocked.
The B3 mm metadata changed to source units. Use the Phase C fingerprint for new splits.

Use a clean checkout. From ml/ follow [setup](../../../ml/README.md) with Python 3.14.3
and the pinned full CPU stack. CI uses Python 3.13 and requirements-ci.txt without torch.
The requirements ZIP is unnecessary at runtime. Use fresh run IDs or a separate clean checkout.
The PowerShell examples assume the working directory is ml/.

## SYNTHETIC software checks

```powershell
$env:OMP_NUM_THREADS = '2'
$env:MKL_NUM_THREADS = '2'
$py = '.venv/Scripts/python.exe'
& $py -m pytest -q
& $py training/run_baselines.py --task synthetic --run-id SYNTHETIC-v02-base
& $py training/run_cnn.py --task synthetic --run-id SYNTHETIC-v02-cnn
& $py scripts/p2_evaluate.py evaluate --runs artifacts/SYNTHETIC-v02-base/majority_class artifacts/SYNTHETIC-v02-base/logreg artifacts/SYNTHETIC-v02-cnn/cnn1d --out artifacts/SYNTHETIC-v02.json
& $py training/run_baselines.py --task synthetic_regression --run-id SYNTHETIC-reg-v02-base
& $py training/run_cnn.py --task synthetic_regression --run-id SYNTHETIC-reg-v02-cnn
& $py scripts/p2_evaluate.py evaluate --runs artifacts/SYNTHETIC-reg-v02-base/train_fold_mean artifacts/SYNTHETIC-reg-v02-base/ridge artifacts/SYNTHETIC-reg-v02-cnn/cnn1d --out artifacts/SYNTHETIC-reg-v02.json
& $py scripts/p2_evaluate.py validate
```

The binary smoke ran at d39cdf5. Use that revision to reproduce its original metadata.
Regression support and explicit task_kind arrived at c86ef60. Regenerate both sides of
comparisons together. The fixture generator uses seed 0 for the input arrays. Training,
splitting and evaluation default to 3103. Generated data stays local. Never publish these runs.

## Historical prerequisites before B2

For the verified m07 snapshot use [Phase C](PHASE_C.md) and [Phase D](ERROR_ANALYSIS.md).

1. Resolve access per the provenance record. Verify terms and acquisition date, archive
   name, release and SHA-256 under data/raw/kimore or data/raw/uiprmd. Record local
   inventory with `python scripts/data_inventory.py --dataset kimore` or uiprmd.
2. Verify author schema, labels, joint geometry and missing files. Implement the actual
   KIMORE reader or confirm and promote m07 parsing with tests. Register verified channels
   in features/movement.py and the adapter. Never put a SYNTHETIC marker on real files.
   The current software deliberately refuses these unverified inputs.
3. After verification run the following for the selected dataset, changing both dataset
   and split ID for fallback. Preserve the manifest and inspect counts before training.

```powershell
& $py scripts/p2_dataset.py validate --dataset kimore
& $py scripts/p2_dataset.py inventory --dataset kimore
& $py scripts/p2_dataset.py make-folds --dataset kimore
& $py scripts/p2_dataset.py check-folds --dataset kimore --manifest data/splits/kimore_ex1_subject5fold_v2.json
```

4. After documenting the source-level licence/terms and any additional institutional or
   lecturer clearance that actually applies, create a local data/training_permissions.json
   records array only after the archive, dataset version, fingerprint and schema have been
   verified. This is an internal project training-readiness gate, not an extra licence
   condition imposed by PDDL 1.0. For UI-PRMD, the authors' PDDL 1.0 statement is the
   source-level basis for reuse of the copyright/database rights it covers; do not describe
   the local record as a separate author grant. Each unique permission_id needs dataset
   (KIMORE or UIPRMD), status GRANTED, evidence pointer, schema_verified true, matching
   dataset_version and dataset_fingerprint. Never put personal details or credentials in
   these files. A CLI ID alone cannot grant use.
5. Run both training scripts with the selected task, separate unique run IDs and
   `--permission-id` referencing the reviewed local record. Use one frozen split.
   Resume interrupted CNN folds with `--resume` and the same inputs, source and seed.
   Evaluate all three model directories together as above. Missing files exit 2 during
   validation, invalid splits 4, refused grants 5 and failed training 6. Evaluation rejects
   unmatched inputs with 3. Never select a model or drop a fold after seeing test performance.
6. Keep run_config.json, split.json, tuning.json, fold_result.json, history.json,
   prep_state.json, best.pt, predictions.csv and evaluation JSON restricted under artifacts/.
   Only evaluation output inside that root includes per-subject and largest-error diagnostics.
   Inspect actual run logs for resources, configuration, exclusions, failed attempts and uncertainty.
7. Publication requires a separately reviewed permissions.json entry for the same
   permission_id and dataset, status GRANTED. Use a clean commit. Use
   `python scripts/p2_evaluate.py publish --runs <three model directories> --test-summary "<verified checks>"`
   only after authorisation, inspect the bundle locally, validate it, and review the folder
   allowlist in published_runs.json separately. Never add local inputs or dry runs.
   See HANDOFF.md for integration and docs/experiments/p2/VERIFICATION.md for verification.

## B2 · raw audit without training

From ml with the ML virtual environment, use an empty protected data root (default
data, or REHAVERSE_ML_DATA_ROOT). Keep development fixtures separate.

1. Download only README.md and both segmented ZIPs listed in the [source ledger](DATA_ACCESS_AND_PROVENANCE.md)
   from [Zenodo 23104965](https://zenodo.org/records/23104965) into raw/uiprmd.
   Match publisher MD5 values before proceeding. Preserve the supplied names.
2. Run `python scripts/audit_m07.py`. This verifies pinned archive SHA-256, paths,
   episode grid and CRC, stages only Kinect m07 positions, then runs the adapter
   and inclusion-v2 checks. The resulting raw/uiprmd/zenodo-23104965-v1.0 directory
   contains a private inventory.json with relative paths and the raw fingerprint.
   A second extraction refuses to overwrite it. Use a fresh root for reproduction.
3. For KIMORE preserve the Drive hierarchy below raw/kimore from CG and GPP to
   Es1/Raw (JointPosition and TimeStamp CSV) and Es1/Label (ClinicalAssessment XLSX).
   Compare sizes and Drive checksums, retaining duplicate metadata separately.
   Run `python scripts/data_inventory.py --dataset kimore` for local file hashes.
   The workbook review used local read-only inspection with openpyxl. No verified
   recording-level join is available. Do not manufacture a join or a permission file.
4. For both datasets, the ordinary p2_dataset.py validate and inventory commands
   should exit 2 pending the conditions in [DATA_SHEET.md](DATA_SHEET.md).
   The isolated audit has no route to the model runners. Do not create folds yet.
