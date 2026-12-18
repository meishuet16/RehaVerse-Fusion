# P2 offline benchmark report · v0.2

Lee Mei Shuet · [main B2 merge](https://github.com/meishuet16/RehaVerse-Fusion/commit/14425ae9a1c3090d2f837676d5a7d2fd9ec9b1e9) · [Issue #1](https://github.com/meishuet16/RehaVerse-Fusion/issues/1) · Updated 18 December 2026

**A5 real-data evaluation remains BLOCKED.** The official UI-PRMD v1.0 raw m07 archives have now been acquired and structurally audited, and a KIMORE Exercise 1 source snapshot has been inventoried. However, neither dataset is ready for model fitting: KIMORE still lacks a defensible recording-to-cTS join and confirmed use terms; UI-PRMD still needs P3 confirmation of coordinate interpretation and shared geometry/eligibility. No real participant folds, model training runs, held-out predictions or real performance metrics exist. The synthetic runs below validate software behaviour only; they are not research findings.

## Research question and data

The submitted proposal §§2.3, 3 and 5 asks whether a scratch temporal model improves on a simple training-fold predictor and a feature model for unseen participants. The primary task predicts recording-level clinical total score (cTS) for KIMORE Exercise 1, a two-handed bar lift. The fallback classifies raw UI-PRMD Kinect m07 shoulder abduction episodes as correct or suboptimal only if KIMORE proves unusable. A3 separately needs the raw m07 rule comparison.

| Source | Evidence | Remaining dependency |
|---|---|---|
| KIMORE Exercise 1 | 240 source files preserved: 81 JointPosition streams with matching clocks and 78 ClinicalAssessment workbooks across 78 participant-folder keys. No RGB/depth video acquired. | 77 workbooks contain numeric Exercise 1 clinical TS and one is empty, but there is no trial key. Six streams across three repeat-recording subjects are ambiguous; one folder/workbook identity mismatch, one missing score row and malformed streams remain. The remaining 71 are structural candidates only. Confirm score scale, recording-level linkage, timing semantics and permitted use of clinical sheets/derived results with the authors and lecturer. No scores were joined to recordings. |
| UI-PRMD raw m07 | Official [Zenodo 23104965 v1.0](https://zenodo.org/records/23104965) segmented archives acquired; published MD5 values and ZIP CRCs verified. Dataset is dedicated under PDDL 1.0 for the rights it covers. | 200 Kinect/Positions files across 10 subjects (100 per condition), 66 values/frame, 45–165 frames, 14,553 frames total; all passed structural inclusion-v2. P3 must still confirm axis order, handedness, vertical, parent-relative reconstruction and active side before geometry/model features are accepted. Nominal 30 Hz is a source assumption; files have no timestamps. |
| Processed Vicon | Proposal §6.1 reports two aligned/scaled 63 × 229 × 117 arrays. | No permitted local copies were independently rechecked. Excluded from raw m07 scoring and A3 geometry. |

See [provenance](DATA_ACCESS_AND_PROVENANCE.md) and the [data sheet](DATA_SHEET.md) for the full audit and evidence boundaries. The internal training-readiness record, aggregate publication review and published-run allowlist are separate controls. No participant-level data or predictions are published.

## B2 acquisition and structural audit · 17 December 2026

The P2 B2 ingestion work was merged into `main` at `14425ae9`. For KIMORE, the preserved snapshot covers the selected Exercise 1 JointPosition/TimeStamp and ClinicalAssessment sources only. File presence and workbook structure were checked, but repeated recordings, identity disagreement, missing score and timing/tracking semantics prevent a validated recording-level target population. The existing `ACCESS_PENDING`/ambiguous-join safeguards remain in place; no synthetic key, workbook order or subject-level score broadcast was used.

For UI-PRMD, the two official Zenodo v1.0 archives were checksum/CRC-verified and the segmented Kinect m07 subset was audited. The 200-file grid and subject/condition grouping are structurally verified. This clears source acquisition and structural parsing, **not anatomical geometry or model readiness**. The 22-joint order includes parent-relative positions; treating all coordinates as global would produce invalid geometry. P3 must confirm component orientation, vertical, reconstruction and active side before the raw positions are used for feature derivation or fuzzy comparison. The files contain no timestamps; use nominal 30 Hz only as a documented source assumption.

The source-level PDDL 1.0 dedication for UI-PRMD does not replace applicable privacy, course or institutional requirements. KIMORE clinical spreadsheet/derived-publication terms remain unresolved. No local training permission record or aggregate publication approval has been created for either source.

## Current implementation and evaluation protocol

| Component | Implementation |
|---|---|
| Inclusion | inclusion-v2 validates shape, channel order, labels, subject keys, finite data, clocks and duplicates. No target imputation. Gaps above 250 ms are excluded. Counts and reasons stay in local inventories. |
| Outer split | Sort subject keys, shuffle with seed 3103, assign round-robin to five folds if feasible. Planned IDs are `kimore_ex1_subject5fold_v2` and `uiprmd_m07_subject5fold_v2`. No real manifests exist. |
| Inner split | From each outer-training population hold out about 20% of subjects, minimum one, with seed 3103 plus fold index. Hash the fingerprint, settings, subject and recording assignments, including validation. Regenerate and compare before fitting. |
| prep-v2 | Linear interpolation to 128 points over observed time. Prefer timestamps, otherwise use a documented uniform rate and (N−1)/Hz duration. Fit channel scaling on inner training only. |
| feat-v2 | For each ordered channel use minimum, maximum, mean, population SD and excursion (maximum minus minimum), then elapsed seconds once. Only fixture channels are registered. Arm angles and torso lean require verified geometry. |
| Regression | Mean of outer-training labels. Standardised Ridge selects alpha from 0.1, 1 and 10 by inner MAE, preferring larger alpha on ties. Refit scaling and Ridge on outer training. |
| Classification | Outer-training majority and unweighted logistic regression on standardised features with C=1 and max_iter=1000. No test-informed balancing. |
| cnn-v2 | B × C × 128 → Conv1d 32 kernel 5 padding 2 → ReLU → MaxPool1d 2 → Conv1d 64 kernel 3 padding 1 → ReLU → global mean → Linear(64,1). Fresh random weights per fold. |
| Objective | MSE on inner-training-standardised targets, inverse scaling for cTS MAE. Binary uses one logit with BCEWithLogitsLoss, positive means class 1. Add 0.0001 × sum of squared trainable non-bias weights. |
| Optimisation | Adam, learning rate 0.001, weight decay zero, batch 16, maximum 100 epochs. Restore the best qualifying checkpoint using validation MAE or binary BCE, improvement above 0.0001 and patience 10. CNN does not refit on validation. |

Match completed prediction sets by dataset, version, fingerprint, split hash, recording, subject, fold and truth. Reject incomplete coverage. Report each fold and recording-weighted pooled out-of-fold MAE, mean signed error, RMSE and residual quantiles. Review largest errors locally. For classification report fixed-class Macro-F1, support, both recalls, true-row confusion counts and coverage. Zero actual support yields unavailable recall. Count failed attempts separately. Suppress public fold metrics below two subjects or five recordings.

Use 2,000 paired subject-cluster bootstrap draws with replacement, seed 3103. Each draw retains all recordings of each sampled subject, including repeated clusters. Report 95% percentile bounds and valid replicate counts. Predictions stay fixed. The intervals exclude retraining and split variability. Report negative comparisons and uncertainty without test-set tuning. See the [model card](MODEL_CARD.md).

## SYNTHETIC software evidence only

Both clean CPU runs used generated dev arrays with 12 artificial subject groups, 48 recordings, 12 channels, 61 summary features, 8,225 CNN parameters and five folds. Each of the six model runs produced 48/48 predictions. The generator seed was 0. Model, split and bootstrap base seed was 3103. Windows, Python 3.14.3, NumPy 2.5.5, scikit-learn 1.10.0, PyTorch 2.15.0+cpu, two torch threads. [Exact commands](REPRODUCTION.md) use datasets_v2.json, baselines_v1.json (current filename), cnn_v2.json and featmodel-v2.

| SYNTHETIC task and clean commit | Model | Software check estimate [95% interval] |
|---|---|---|
| Regression · c86ef60 | Training mean | MAE 11.063 [8.344, 13.629] |
| Regression · c86ef60 | Ridge | MAE 14.184 [11.112, 17.842] |
| Regression · c86ef60 | CNN | MAE 11.054 [8.345, 13.560] |
| Binary · d39cdf5 | Majority | Macro-F1 0.333 [0.333, 0.333] |
| Binary · d39cdf5 | Logistic | Macro-F1 0.583 [0.437, 0.708] |
| Binary · d39cdf5 | CNN | Macro-F1 0.455 [0.357, 0.500] |

SYNTHETIC Ridge exceeded the mean predictor’s error by 3.121 artificial units. The CNN-minus-mean MAE interval crossed zero [−0.269, 0.231]. These outcomes check reporting logic only. The fixtures have no clinical or deployment meaning.

| SYNTHETIC run | Regression | Binary |
|---|---|---|
| Local report under ml/artifacts/ | SYNTHETIC-reg-v02.json | SYNTHETIC-v02.json |
| Split | synthetic_regression_subject5fold_v2 | synthetic_dev_subject5fold_v2 |
| Dataset SHA-256 | 27d0714a01c218c3008ed8ac563d97a5ffcdcebbbdc395b72e318892f997f5b6 | 148eb0b3c6956bbf72d1146afa015d4ed6cf8fc8c1a43977b1ecc1dfa324b300 |
| Split SHA-256 | 41eb75ef5ed405a9777a4284fd5b628ed951003151cd7591bd74f5303e8712e0 | 29f2db3cb6b9cea284c929ee7c4b35b61fdcceb2b8e555eace252b77cdb0235b |
| Best epoch / epochs run by fold | 1/11, 5/15, 6/16, 3/13, 6/16 | 27/37, 1/11, 43/53, 1/11, 72/82 |
| Summed CNN fold runtimes | 2.415 s | 3.620 s |

## Trust, limitations and traceability

P2 provides offline research evidence to team evaluators. No output is routed to trainee feedback or replaces supervisor judgement. A reviewer should check exclusions, uncertainty, provenance and mismatches before release, withhold questionable results and rerun all comparators on a newly versioned population after corrections. Preserve failed runs privately.

Kinect geometry and deliberate m07 variations cannot establish webcam generalisation or clinical error types. Potential disparities across cohorts and tracking conditions remain unmeasured. Only analyse permitted groups with adequate sample sizes and denominators. Never infer demographics. Public outputs exclude identifiers and individual scores. Local CPU budgets, early stopping and fixed grids limit compute. External access is needed for source acquisition, not live inference. See [gates](GATES.md) for retention, withdrawal and consent.

| Proposal link | Status | Evidence or dependency |
|---|---|---|
| O3/A5, P2-T02–T06 | PASS for SYNTHETIC software only | Matched runs above and [verification](VERIFICATION.md) |
| O3/A5, P2-T07 | BLOCKED | Authorised recordings, verified geometry, real performance and error analysis |
| O2/A3, P2-D02 | IN_PROGRESS | Raw m07 source and structural grid verified; P3 geometry acceptance and shared frozen subject folds remain pending |
| O6, P2-F01–F05 and T10 | IN_PROGRESS | Isolated API and Research Lab checked. P1 mounting, richer evidence and permitted real results pending. |
| O3/A8 and O5/A6 | BLOCKED | Interim NO_GO pending joint review, no approved pilot or matched pairs |

See [handoff](HANDOFF.md), [traceability](traceability.csv) and [AI-use record](ai_use.csv). OpenAI Codex assisted with implementation, tests and drafting. Lee Mei Shuet remains responsible for checking the work and disclosure before assessed use. No teammate verification is claimed.
