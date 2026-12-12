# P2 offline benchmark report: status, protocol and reproducibility

Owner: P2 (Lee Mei Shuet) · Branch `feat/p2-ml-research` · Status as of 12 Dec 2026 (Phase 07).
Reproduction steps: [REPRODUCTION.md](REPRODUCTION.md).
This is P2-owned repository documentation. It does not modify the submitted proposal and does
not claim that any other team deliverable is complete.

> **Headline: no real benchmark results exist yet.** Neither dataset could be obtained from its
> official distribution, and no permission has been verified, so no model has been trained or
> evaluated on real data and no metric has been published. Everything below is implemented and
> tested software plus a predeclared protocol. Only synthetic smoke runs have executed (§8).

## 1. Research question

How accurately do simple and learned models trained offline on public skeleton data predict
movement-quality labels under subject-independent evaluation, and does a from-scratch 1D CNN
improve on training-fold and feature baselines?

- **Primary:** KIMORE Exercise 1 (two-handed bar lift), Kinect skeletons, recording-level
  clinical total score (cTS), regression.
- **Approved fallback:** UI-PRMD m07 (standing shoulder abduction), binary correct vs
  suboptimal.

The two tasks are never merged, and neither is connected to webcam users
(`Analysis.learned_result` stays null).

## 2. Data and permissions

Details are in [DATA_ACCESS_AND_PROVENANCE.md](DATA_ACCESS_AND_PROVENANCE.md).

| | KIMORE (`KIMORE_CTS_REGRESSION`) | UI-PRMD (`UIPRMD_M07_BINARY`) |
|---|---|---|
| Official source reachable (12 Dec 2026, rechecked in Phase 07) | No (connection refused/timeout) | No (page redirects to 404, now HTTP 403) |
| Terms verified | No | No (secondary sources say PDDL, not verified) |
| Permission registry ([permissions.json](permissions.json)) | none | none |
| Files obtained | none | none |
| Eligible subjects / recordings | **unknown, nothing measured** | **unknown, nothing measured** |

## 3. Protocol (frozen before any real result)

| Step | Definition | Code |
|---|---|---|
| Inclusion | `inclusion-v1`: fixed-order checks; no imputation; duplicates and aliases exclude every copy; dataset fingerprint | `ml/datasets/validation.py` |
| Splits | 5 outer folds grouped by subject, seed `20261212`; split IDs `kimore_ex1_subject5fold_v1` and `uiprmd_m07_subject5fold_v1`; frozen, with a hash bound to the fingerprint | `ml/common/splits.py` |
| Preprocessing | `prep-v1`: linear resampling to 128 steps; no re-centring; channel scaler fitted on inner-training recordings | `ml/preprocessing/transforms.py` |
| Features | `feat-v1`: per joint, excursion, path length and temporal SD, plus duration (13 features for UI-PRMD) | `ml/features/movement.py` |
| Baselines | training-fold mean (cTS); majority class with ties to the smallest label | `ml/models/baselines.py` |
| Feature models | scaler → Ridge (alpha 0.01–100) and scaler → balanced logistic regression (C 0.01–10), tuned with GroupKFold over subjects inside the outer training fold | `ml/models/feature_models.py` |
| CNN | `cnn-v1`: 3 × Conv1d(k5) blocks (16/32/64), global average pooling, Linear(64, 1); 18,257 parameters for 66 channels; random initialisation; Huber loss (regression) or BCE-with-logits (binary) | `ml/models/cnn.py` |
| CNN training | AdamW, lr 1e-3, weight decay 1e-3, batch 16, ≤ 100 epochs, patience 15, 20% validation subjects from the outer training fold, CPU | `ml/configs/cnn_v1.json`, `ml/training/cnn_trainer.py` |
| Primary metrics | KIMORE: recording-weighted out-of-fold MAE in original cTS units. UI-PRMD: macro-F1 over (correct, suboptimal), plus per-class recall | `ml/evaluation/` |
| Uncertainty | subject-cluster bootstrap, 2,000 replicates, seed `20261212`, 95% percentile interval; draws shared by all models (paired) | `ml/evaluation/bootstrap.py` |

**What the intervals mean:** they reflect uncertainty from which subjects were sampled, with the
out-of-fold predictions held fixed. They do not include retraining, fold-assignment or seed
variability. Differences between models are described only by whether their paired interval
excludes zero; there are no significance tests.

**Reading UI-PRMD macro-F1:** with balanced classes, the majority baseline scores about 0.33 on
macro-F1 regardless of the data, while random guessing scores about 0.5. Beating the majority
baseline on macro-F1 is therefore a low bar; per-class recall and the confusion matrix must be
read alongside it.

## 4. Results

**None.** No real run has executed (exit code 5: permission pending, or 2: data unavailable).
No `docs/experiments/<run_id>/` folder exists, and `python scripts/p2_evaluate.py validate`
reports `no published runs found`. When real outputs exist, the published manifests and
`evidence.json` will be the only source of figures for this section. Results will be reported
whatever their direction, including a CNN that does not beat the training-fold mean or
majority baseline.

## 5. Error analysis (prepared, not yet applicable)

The evaluation reports, for every model:

- fold-to-fold variability, with per-fold cells suppressed below 2 subjects or 5 recordings;
- residual quantiles and mean signed error (regression);
- the confusion matrix, predicted-class counts and absent classes (classification);
- generated findings that state the direction of the paired interval.

No subject-level tables, individual scores or predictions are published.

## 6. Limitations (known before any result)

- **Small samples:** UI-PRMD has 10 healthy subjects (2 per test fold). KIMORE's usable count
  is unverified; the 78 recruited participants are not assumed usable.
- **Labels:** UI-PRMD "suboptimal" episodes were performed deliberately by healthy subjects.
  They support no error type, severity or patient inference. Semantics, range and linkage of
  KIMORE cTS are unverified.
- **Sensors and domain:** these are Kinect v2 / Vicon research skeletons. Coordinate axes are
  unconfirmed (components named `c0..c2`), so angle, trunk and smoothness features were left
  out. No transfer to webcam pose is claimed or tested.
- **Format assumptions:** the UI-PRMD parser follows the paper, not the files themselves.
  KIMORE has no parser until its layout is verified.
- **Compute:** CPU only. The CNN is not retrained on the full outer-training fold after early
  stopping.

## 7. Reproduction (from `ml/`, full environment)

```bash
python -m venv .venv && .venv/Scripts/python -m pip install -r requirements.txt --extra-index-url https://download.pytorch.org/whl/cpu
.venv/Scripts/python scripts/env_smoke.py
# after placing authorized files under ml/data/raw/<dataset>/ and recording a GRANTED permission:
.venv/Scripts/python scripts/p2_dataset.py validate --dataset uiprmd
.venv/Scripts/python scripts/p2_dataset.py make-folds --dataset uiprmd --summary-out <path>
.venv/Scripts/python training/run_baselines.py --task uiprmd --permission-id <ID>
.venv/Scripts/python training/run_cnn.py --task uiprmd --permission-id <ID>
.venv/Scripts/python scripts/p2_evaluate.py evaluate --runs artifacts/<run>/majority_class artifacts/<run>/logreg artifacts/<cnn_run>/cnn1d
.venv/Scripts/python scripts/p2_evaluate.py publish  --runs <same model dirs>
.venv/Scripts/python scripts/p2_evaluate.py validate
.venv/Scripts/python -m pytest            # all ML tests; CI runs the subset without PyTorch
```

## 8. Synthetic smoke evidence (software checks only, not results)

On 12 Dec 2026, on random synthetic data (12 subjects, 48 recordings, 5 folds), the pipeline
completed:

- baselines from commit `70415b3`, clean tree;
- the CNN from source hash `b8f10dcc…`, which equals commit `79d4baa`;
- `p2_evaluate.py evaluate` with matched coverage of 48/48 recordings and 12 subjects;
- refused publication (exit 5);
- a synthetic dry-run bundle outside `docs/`, which the validator correctly rejects as
  synthetic (exit 7).

No numbers from these runs are reported as findings.

## 9. Traceability (P2 scope)

The O3 and A5 identifiers come from the submitted proposal, which could not be read during
implementation. The mapping column must be **confirmed by P2 against the proposal** before it is
cited.

| Proposal item (confirm) | P2 deliverable | Implemented | Tested | Executed on real data |
|---|---|---|---|---|
| O3 (offline learned-model benchmark) | KIMORE cTS regression pipeline | yes | yes (synthetic) | **blocked**: access and layout pending |
| O3 | UI-PRMD m07 fallback pipeline | yes (paper-documented format) | yes (synthetic) | **blocked**: source unavailable |
| O3 | Subject-grouped frozen folds and leakage checks | yes | yes | blocked |
| O3 | Baselines: mean/majority and Ridge/logistic | yes | yes | blocked |
| O3 | Scratch 1D CNN with early stopping | yes | yes (full environment) | blocked |
| A5 (evaluation evidence) | MAE / macro-F1 with subject-cluster CI and paired differences | yes | yes | blocked |
| A5 | Fail-closed aggregate publication and validator | yes | yes | nothing eligible to publish |
| A5 | Data provenance and permission record | yes | n/a | permission **pending** |
| A5 | Read-only benchmark API (`GET /benchmark/runs`, `/runs/{id}`), fail-closed evidence reader | yes | yes (isolated app) | **awaiting P1 router registration**; serves `[]` until a run is published |
| A5 | Research Lab UI at `/research` (comparison, explorer, error analysis, limitations, all data states) | yes | yes (fixtures; browser at 1440/1024/390/320 px) | shows the honest "not available" state until registration and real runs |

## 10. Report-ready text (no results yet)

**Methodology.** We benchmarked movement-quality models offline on public skeleton data under
subject-independent evaluation. The primary task regresses the KIMORE Exercise 1
recording-level total score from Kinect skeletons. The fallback task classifies UI-PRMD m07
repetitions as correct or suboptimal. Each task uses five outer folds grouped by subject and
frozen before any result. For each task we compare a data-free baseline (training-fold mean or
majority class), a feature model (Ridge or balanced logistic regression tuned inside the
training fold) and a 1D CNN trained from scratch with early stopping on held-out training
subjects. We report out-of-fold MAE (regression) or Macro-F1 with per-class recall
(classification), with 95% subject-cluster bootstrap intervals shared across models.

**Results.** No real results are available. Neither official dataset distribution could be
reached (rechecked 12 Dec 2026), and no data permission has been verified, so no model was
trained or evaluated on real data. The pipeline, evidence validator, API and Research Lab were
verified on synthetic and test-fixture data only. Those checks show that the software works.
They say nothing about model performance.

**Interpretation constraints.** When results exist they will be reported whatever their
direction, including a CNN that does not beat its baseline. They are offline research
benchmarks on small public datasets. They are not validated for clinical use and are never
used as feedback on a RehaVerse session.
