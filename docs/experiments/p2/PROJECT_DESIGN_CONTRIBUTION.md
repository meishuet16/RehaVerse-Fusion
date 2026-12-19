# P2 Project Design contribution · offline evaluation

Lee Mei Shuet · SCSE3103 · Next Level · 17 December 2026 · [Issue #1](https://github.com/meishuet16/RehaVerse-Fusion/issues/1)

Draft for the 21 December group design. Source anchors are the lecturer's v1.0 instruction
§§4–9, submitted proposal §§2–8 and Appendix A, v0.2 P2 §§3–10 and implementation defaults §6.
**Updated after Phase F.** The binary fallback was evaluated privately. The question is whether a temporal model improves on simpler
predictors for recordings from unseen participants. No real performance claim is available.

## Where the research runs

```mermaid
flowchart TD
  subgraph Local["Restricted offline ML workspace"]
    A[Acquire official release] --> B[Verify provenance and permission]
    B --> C[Check labels, subjects, clocks and joints]
    C --> D[Freeze subject folds and inner holdouts]
    D --> E[Preprocess recordings]
    E --> F[Extract movement features]
    F --> G[Ridge or logistic regression]
    E --> H[Scratch 1D CNN]
    D --> I[Training mean or majority]
    G --> J[Evaluate identical held-out recordings]
    H --> J
    I --> J
    J --> K[Review aggregate evidence for release]
  end
  K -->|Grant and allowlist required| L[Read-only benchmark API]
  L -->|P1 registration pending| M[Research Lab]
```

P1 supplies the shell, identity and central routing. The web process reads files without
importing training libraries. P3 owns perception, validity decisions and Mamdani reasoning.
P2 will share verified raw m07 eligibility and folds for P3's separate A3 comparison. P4 owns
DTW replay, original-time pauses and supervisor review. P4 can cite released aggregates
in the demo. Neither replay alignment nor a session score feeds training. No benchmark
output changes feedback, prescriptions or a supervisor's decision.

## Data and release criteria

| Task | One target per recording | Decision before use |
|---|---|---|
| KIMORE_CTS_REGRESSION · A5 primary | Clinical total score (cTS) linked to Exercise 1 Kinect skeletons, two-handed bar lift | Verify terms, exercise token, units, subject ID and unique score join. A timeout alone cannot justify switching. |
| UIPRMD_M07_BINARY · A5 fallback | Raw Kinect shoulder abduction episode, 0 correct or 1 suboptimal. The label gives no specific error cause. | Document unusable KIMORE terms, linkage or grouping first. Verify official raw files, class mapping and participant keys. |
| UIPRMD_M07_RULE_COMPARISON · A3 | Same raw episode labels, correct false flags and suboptimal misses as separate rates | P3 compares crisp and fuzzy methods on identical eligible IDs using training-only references and thresholds. Exclude pause. |

The proposal §6.1 processed Vicon angles were aligned and scaled before ingestion.
They cannot establish raw Kinect geometry or timing. See the [access ledger](DATA_ACCESS_AND_PROVENANCE.md)
for the historical KIMORE timeout and UI-PRMD PDDL 1.0 source and archive 403s.
B2 acquired both sources. KIMORE has 81 candidate streams across 78 people,
including repeat recordings without separate score keys. UI-PRMD has 200 structurally
valid m07 episodes across 10 people. Parent-relative geometry needs reconstruction.
At B2 neither dataset was cleared for training. [Phase C](PHASE_C.md) subsequently verified raw m07 for offline A5. See the [observed schema](DATA_SHEET.md).

Record release version, source, date, archive hash, licence and permitted uses in the
[inventory](data_inventory.csv). Keep original files, paths and identity linkage restricted,
with separate pseudonymous subject and recording keys. Reconcile files against the release.
Reject missing or ambiguous targets, duplicates, invalid channels, non-finite frames,
non-increasing times or gaps above 250 ms. Count first exclusions and keep all reasons
locally. Never impute labels. Fingerprint accepted values, timestamps, labels and inclusion
settings. Bind that fingerprint to the split hash and recheck both before fitting.
Real channel geometry still requires verified axes, units, joints and vertical direction.

## Comparing the models

Shuffle sorted subject IDs with seed 3103 and allocate round-robin to five fixed outer
folds. Every recording of one person stays together. Hold out about 20% of each training
complement by subject for selection (seed 3103 plus fold index). Reject infeasible folds.
Fit transforms on training subjects only. Freeze choices before opening the outer test fold.

* The outer-training mean or majority tests whether movement inputs add value at all.
* Summarise each channel by minimum, maximum, mean, population SD and range, adding
  duration once. Standardised Ridge limits instability from correlated features. Choose
  alpha 0.1, 1 or 10 by inner MAE, favouring larger alpha on ties. The fallback uses
  unweighted logistic regression with C=1. Fit final feature pipelines on outer training.
  These summaries discard ordering.
* A small 1D CNN can learn local movement patterns that summaries miss. Interpolate over
  observed time to 128 steps and standardise channels. Input is batch × channels × 128.
  Apply padded Conv1d (32 filters, width 5), ReLU, max pooling by two, padded Conv1d
  (64 filters, width 3), ReLU, temporal mean and one linear output. Pooling loses precise
  timing and a small cohort can still lead to overfitting.
* Start each fold from random weights. Use Adam at 0.001, batch 16, zero weight decay
  and explicit L2 of 0.0001 times squared non-bias weights. Minimise MSE on standardised
  cTS and select by original-unit validation MAE, or use binary cross-entropy with logits
  and select by validation BCE. Restore the best checkpoint after ten epochs without
  improvement above 0.0001 or at 100 epochs. CNN fitting excludes validation subjects.

## Evaluation and interpretation

Require exactly one prediction per eligible outer-test recording per model. Reject
incomplete comparisons. Report exclusions, attempted and evaluated counts, fold results
and pooled out-of-fold results. Never tune on test errors.

* Primary MAE weights each recording equally. RMSE highlights large errors. Inspect
  signed bias, subject-weighted MAE and largest residuals locally. Correlation alone
  cannot measure agreement and is outside the current release schema.
* For fallback, report Macro-F1, recall per class and confusion counts (actual rows,
  predicted columns). A class without actual examples has undefined recall. A class
  with no true positives contributes zero F1. Check participant errors and coverage
  locally to identify concentration of failures.
* Resample participants with replacement 2,000 times at seed 3103, including all their
  recordings on each draw. Use shared draws for paired model differences and report
  2.5th and 97.5th percentiles and valid draw counts. This preserves within-person
  dependence. Fixed predictions omit retraining and split uncertainty. Report a loss
  against the baseline even when it contradicts the hypothesis.

## Research Lab and oversight

At /research, select task and run. Compare only matching dataset versions, splits and
populations. Show provenance, model, commit, seed, coverage, metrics, intervals and
limitations. Run date, detailed model version, resource use and curves need an approved
metadata extension. [Handoff](HANDOFF.md) describes the GET envelopes and release checks.

Show loading during fetch, an empty list for no published runs, unavailable for missing
service, and distinct errors for invalid responses or failed requests. Exclude rejected
records from charts. Never convert missing metrics to zero. The server checks permissions,
allowlist, digest and comparison consistency. A human reviewer must also check provenance,
small cells and disclosure risk. Withhold questionable releases. Keep raw video, participant
predictions, identifiers and weights out of Git and API responses. No patient-facing cTS,
diagnosis, safety or recovery claim. No collection without lecturer approval, an approved
protocol and consenting healthy adults. See [conditional gates](GATES.md).

## Proof of concept and acceptance

**Software fixtures.** The [earlier six model checks](P2_BENCHMARK_REPORT.md) exercise
both tasks. A new asymmetric matrix test holds coverage constant while changing one
reported score. Each contradiction used to pass the reader and is now rejected. A
second case distinguishes absent recall from a measured zero. See [verification](VERIFICATION.md)
and [reproduction](REPRODUCTION.md). These checks establish software behaviour only.

### Acceptance register

The [requirement register](traceability.csv) is part of this draft. Each D01–D07,
F01–F05 and T01–T10 row identifies the expected behaviour, verification, evidence,
dependency and status. PASS on a software row covers only the stated check.

| Proposal | Expected behaviour and verification | Current evidence | Dependency and status |
|---|---|---|---|
| A3 | Compare false flags and misses by fold on the same m07 recordings | [Handoff](HANDOFF.md) specifies denominators | Geometry, frozen folds and P3 evaluation · BLOCKED |
| A5 | Compare three models on unseen people, check prediction coverage and inspect failures | [Private evaluation](ERROR_ANALYSIS.md) and [evaluator UI](PHASE_F.md) | Fallback evaluated, publication pending |
| A6 | Check sync p95 ≤100 ms and acceptance ≥75%, compare three modalities on matched sessions by camera quality | [Interim decision](gate_record.csv) | Approval, device feasibility and paired recordings · BLOCKED |
| A8 | Leave one participant out, compare majority, Random Forest and CNN, target Macro-F1 ≥0.80 with class recall and coverage | [Gate checklist](GATES.md) | Approved viable pilot and sufficient labelled trials · BLOCKED |
| O6 | Verify refusal, access controls, traceable human review and linked deletion | P2 reader privacy and failure tests | P1 and P4 integrated, linked deletion evidence still required · PARTIAL |

### AI-use statement

OpenAI Codex assisted Lee Mei Shuet with source comparison, the aggregate validation
change, regression tests, design text and evidence records. Verification included a
failing fixture replay, automated checks and comparison with the proposal and code.
Lee Mei Shuet remains responsible for checking policy, accuracy, licensing and explaining
the work before submission. No individual or team approval is recorded here.
