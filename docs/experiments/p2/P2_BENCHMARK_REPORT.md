# P2 offline benchmark report

Lee Mei Shuet · [Current verification and decisions](P2_COMPLETION.md)

## Research record by checkpoint

1. **Acquisition at B2 (#15).** [Zenodo 23104965 v1.0](https://zenodo.org/records/23104965)
   supplied both UI-PRMD segmented archives. Published MD5 and ZIP CRC checks passed.
   [Source record](DATA_ACCESS_AND_PROVENANCE.md) covers PDDL 1.0 and archive hashes.
   KIMORE Exercise 1 contributed 240 source files across 78 folders, with 81 position
   streams, 81 clocks and 78 workbooks. No RGB or depth video was needed.
2. **Structure at B2.** All 200 m07 Kinect position files passed inclusion-v2.
   Ten subjects supplied 100 episodes per condition in total, 66 components per frame,
   45–165 frames per episode and 14,553 frames overall. No training clearance followed
   from this check. [Historical verification](VERIFICATION.md) records 170 ML tests.
3. **Linkage and geometry at B3 (#43).** KIMORE had 77 numeric exercise scores
   and an empty target. Six streams from three repeat cases were ambiguous. Cross-workbook
   checks reduced the preliminary 71 candidates to 70 after first exclusions.
   Zero recordings have validated trial cTS. Terms, time units and tracking remain open.
   [Data sheet](DATA_SHEET.md) separates overlapping errors. UI-PRMD parent-relative
   channels need rotations for anatomical use. The author conversion permits a sensitivity
   analysis. Gravity, units and the paper versus code rotation order remain uncertain.
4. **Training readiness and experiments (#44).** The proposal fallback used the raw
   ordered m07 channels at nominal 30 Hz, with no anatomical interpretation. Correct = 0,
   deliberately suboptimal = 1. [Phase C](PHASE_C.md) records the source-unit freeze,
   participant isolation, 15 model-fold runs and prediction replay. No KIMORE fit.
5. **Evaluation (#46).** [Phase D](ERROR_ANALYSIS.md) documents pooled errors, paired
   participant resampling and local report hashes. Ten clusters limit inference.
6. **Release (#47, #48, #50).** The evaluator-only application supports approved
   aggregates. The registry is empty. Local use does not authorize release.

## Archived protocol and fixture results · 12 December 2026

The following record preserves the earlier software baseline. Its access failures,
planned methods and status table apply only to that date. Use the chronology above
for current decisions.

## Research question and data

The submitted proposal §§2.3, 3 and 5 asks whether a scratch temporal model improves on a simple training-fold predictor and a feature model for unseen participants. The primary task predicts recording-level clinical total score (cTS) for KIMORE Exercise 1, a two-handed bar lift. The fallback classifies raw UI-PRMD Kinect m07 shoulder abduction episodes as correct or suboptimal only if KIMORE proves unusable. A3 separately needs the raw m07 rule comparison.

| Source | Evidence | Remaining dependency |
|---|---|---|
| KIMORE | Project host timed out | Verify terms, skeletons, subject identity and cTS join |
| UI-PRMD | [Author page](https://www.idahofallshighered.org/vakanski/ui-prmd.html) confirms PDDL 1.0. Both segmented downloads returned HTTP 403. | Acquire official archives and verify raw layout, labels and grouping |
| Processed Vicon | Proposal §6.1 reports exploratory ingestion only | No local recheck. Excluded from scoring. |

See [provenance](DATA_ACCESS_AND_PROVENANCE.md) and the [data sheet](DATA_SHEET.md). No participant data was collected. The training registry, aggregate release permissions and published run allowlist have separate purposes.

## Original implementation and evaluation protocol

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
| O2/A3, P2-D02 | BLOCKED | P3 needs verified raw m07 folds and training-only references |
| O6, P2-F01–F05 and T10 | IN_PROGRESS | Isolated API and Research Lab checked. P1 mounting, richer evidence and permitted real results pending. |
| O3/A8 and O5/A6 | BLOCKED | Interim NO_GO pending joint review, no approved pilot or matched pairs |

See [handoff](HANDOFF.md), [traceability](traceability.csv) and [AI-use record](ai_use.csv). OpenAI Codex assisted with implementation, tests and drafting. Lee Mei Shuet remains responsible for checking the work and disclosure before assessed use. No teammate verification is claimed.
