# P2 reproduction guide: offline benchmark, evidence, API and Research Lab

Owner: P2 (Lee Mei Shuet) · Branch `feat/p2-ml-research` · Written 12 Dec 2026.

This guide covers how to rebuild every P2 result from scratch. **No real result exists yet**
(see [P2_BENCHMARK_REPORT.md](P2_BENCHMARK_REPORT.md) §4). Every step below is implemented and
tested. Steps that need real data stop with an explicit exit code instead of producing numbers.

## 0. What runs where

| Layer | Location | Depends on | Runs on user data? |
|---|---|---|---|
| Offline benchmark | `ml/` | Python 3.12+, NumPy, scikit-learn, PyTorch (CPU) | **Never** |
| Published evidence | `docs/experiments/` | Aggregate JSON written by `ml/scripts/p2_evaluate.py publish` | No |
| Read-only API | `backend/app/benchmark/` | Only the evidence files; no ML imports | No |
| Research Lab UI | `frontend/src/features/benchmark/` at `/research` | `GET /api/v1/benchmark/runs` | No |

`Analysis.learned_result` stays null. No model trained here is connected to webcam sessions.

## 1. Environment

Run from `ml/`. Verified on Windows with Python 3.14.3 (CPU). CI runs Python 3.13 with the
lightweight requirements.

```bash
python -m venv .venv
# Lightweight, CI-equivalent (no PyTorch: CNN tests skip)
.venv/Scripts/python -m pip install -r requirements-ci.txt
# Full research stack (CPU PyTorch)
.venv/Scripts/python -m pip install -r requirements.txt --extra-index-url https://download.pytorch.org/whl/cpu
.venv/Scripts/python scripts/env_smoke.py
```

On macOS or Linux, use `.venv/bin/python`. The backend and frontend set up as described in the
root `README.md` (`scripts/setup.*`, then `scripts/test-all.*`).

## 2. Lawful data acquisition

1. Download only from the official distribution recorded in
   [DATA_ACCESS_AND_PROVENANCE.md](DATA_ACCESS_AND_PROVENANCE.md). Read and record the licence or
   terms first. Do not use mirrors, scraped copies or files from other people.
2. Download only what the task needs: skeleton joint files plus the label file. Never download
   RGB or depth.
3. Place the files under `ml/data/raw/kimore/` or `ml/data/raw/uiprmd/`, or set
   `REHAVERSE_ML_DATA_ROOT`. These paths are git-ignored and must stay that way.
4. Record the permission in [permissions.json](permissions.json) with status `GRANTED`, backed by
   evidence in the provenance record, in a reviewed commit. Without it, training and publication
   refuse to run (exit 5).

**Status (rechecked 12 Dec 2026):** KIMORE's project page timed out after 20 s. The UI-PRMD
page redirects to the university's 404 page, which now returns HTTP 403. Nothing has been
downloaded, and `permissions.json` has no records.

## 3. Validation and fixed folds

```bash
.venv/Scripts/python scripts/data_inventory.py --dataset kimore          # local checksum inventory
.venv/Scripts/python scripts/p2_dataset.py validate    --dataset kimore     # aggregate counts only
.venv/Scripts/python scripts/p2_dataset.py make-folds  --dataset kimore --out <split_manifest.json> --summary-out <summary.json>
.venv/Scripts/python scripts/p2_dataset.py check-folds --dataset kimore --manifest <split_manifest.json>
```

- Use `--dataset uiprmd` / `--task uiprmd` for the fallback study. `--dataset synthetic` runs the
  same pipeline on generated data for software checks only.
- Inclusion is `inclusion-v1`: fixed-order checks, no imputation, duplicates and aliases
  exclude every copy, and the dataset is fingerprinted.
- Folds are five outer folds grouped by subject with seed `20261212`. The split IDs are
  `kimore_ex1_subject5fold_v1` and `uiprmd_m07_subject5fold_v1`. Frozen split manifests are
  hash-bound to the dataset fingerprint, so changed data fails `check-folds`.
- Without data, `validate` prints `unavailable: <DATASET>: <reason>`, gives no counts and exits
  with code 2. Today that reads `KIMORE: ACCESS_PENDING` and `UIPRMD: NOT_FOUND`, which is the
  current, expected output.

## 4. Baselines and CNN

```bash
.venv/Scripts/python training/run_baselines.py --task kimore --split-manifest <split_manifest.json> --permission-id <ID>
.venv/Scripts/python training/run_cnn.py       --task kimore --split-manifest <split_manifest.json> --permission-id <ID>
```

- KIMORE uses the training-fold mean, Ridge (alpha tuned over subject-grouped inner folds) and
  the `cnn-v1` scratch 1D CNN.
- UI-PRMD uses the majority class, balanced logistic regression and the same CNN with a binary
  head.
- Every run writes `ml/artifacts/<run_id>/` (ignored) with a manifest that records the commit,
  seed, split ID, config hash and coverage.
- Runs from a dirty working tree, or against an unfrozen split, are refused.

## 5. Evaluation and publication

```bash
.venv/Scripts/python scripts/p2_evaluate.py evaluate --runs artifacts/<run>/<model> ...
.venv/Scripts/python scripts/p2_evaluate.py publish  --runs <same model dirs>
.venv/Scripts/python scripts/p2_evaluate.py validate
```

- KIMORE reports MAE in cTS points. UI-PRMD reports Macro-F1 and per-class recall. Both use a
  subject-cluster bootstrap (2,000 draws, seed `20261212`, 95% percentile) shared across models,
  so differences are paired.
- `publish` writes only aggregate JSON to `docs/experiments/<run_folder>/`. It refuses synthetic
  runs (exit 7), runs without a `GRANTED` permission (exit 5) and incomplete coverage.
- Making a run visible in the app is a separate, reviewed step: add its folder name to
  [published_runs.json](published_runs.json).

## 6. API behaviour

Implemented in `backend/app/benchmark/`. The full contract is in its `README.md`.

| Request | Result |
|---|---|
| `GET /api/v1/benchmark/runs` | `{"data": [BenchmarkRun...]}`, only eligible, allowlisted, permitted runs; `[]` today |
| `GET /api/v1/benchmark/runs/{run_id}` | One run, or `404 NOT_FOUND` |
| Evidence index or registry unreadable | `503 BENCHMARK_EVIDENCE_UNAVAILABLE` |

**Registration is pending P1.** `backend/app/api/router.py` is P1-owned and unchanged, so the
running app returns 404 for these routes. The patch P1 needs is these two lines:

```python
from app.benchmark import router as benchmark          # with the other imports
api_router.include_router(benchmark.router)             # replacing the "# P2: benchmark.router" comment
```

## 7. Research Lab (`/research`)

- Tabs switch between the KIMORE study and the UI-PRMD fallback. Each shows real status, and
  unknowns read "Not yet verified".
- The comparison chart starts bars at zero, shows 95% intervals, states the direction ("Lower
  is better" or "Higher is better") and has a table view.
- Only runs with the same dataset version and split are compared. A model with several runs in
  a group is listed but not plotted.
- The experiment explorer filters runs and opens a run record (metrics, seed, code version,
  coverage, evidence reference, limitations).
- Error analysis uses only published fields. Methodology and limitations sit in tabs.
- Loading, empty, unavailable, invalid-response and unreachable states each have their own
  message and retry.

To view it with the real app: `scripts/dev-backend.*` and `scripts/dev-frontend.*`, then open
`http://localhost:5173/research`. Until P1 registers the router, the page shows "Published
results are not available here yet". Populated views were checked only with test fixtures
(`frontend/tests/benchmarkFixtures.ts`, version `TEST-FIXTURE-NOT-REAL`).

## 8. Tests

```bash
# from the repo root
scripts/test-all.ps1           # or scripts/test-all.sh: Ruff, backend, contracts, fixtures, cross-module, ML (lite), frontend
# full ML suite including PyTorch tests, from ml/
.venv/Scripts/python -m pytest
```

Actual counts from the final pass are in
[`docs/testing/P2_VERIFICATION.md`](../../testing/P2_VERIFICATION.md).

## 9. Limitations that reproduction does not remove

- The sample sizes are small (UI-PRMD: 10 healthy subjects), so intervals are wide.
- UI-PRMD "suboptimal" repetitions are deliberate errors by healthy people. Labels carry no
  severity and no patient meaning.
- Kinect and Vicon research skeletons are not webcam pose. No transfer is claimed.
- These are offline research benchmarks. Not validated for clinical use.
