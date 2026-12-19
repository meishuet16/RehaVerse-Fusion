# Model card · P2 offline protocol v0.2

**Status** The [Phase C](PHASE_C.md) m07 models completed offline held-out
evaluation and checkpoint replay. No weights are approved for deployment.
KIMORE regression remains a design only. Team evaluators compare
recording-level predictions on a fixed research population. Trainees receive no prediction.
Supervisors retain judgement. No clinical, recovery, safety or transfer claim is supported.

## Fit and selection

The unit is a recording. Sort pseudonymous subject keys, shuffle with Python Random(3103)
and distribute round-robin across five folds. In each complement, shuffle sorted subjects
with 3103 plus the zero-based fold number. Hold out round(0.2 × subjects), minimum one.
Reject infeasible populations. Check class eligibility and freeze the split before fitting.
Training folds share no subjects with their test fold. Repeated trials inherit subject membership.

| Task | Simple predictor | Feature predictor | Scratch cnn-v2 |
|---|---|---|---|
| KIMORE Exercise 1 | Outer-training cTS mean | StandardScaler and Ridge, inner MAE over 0.1, 1, 10, larger alpha on ties | One scalar, inner-training standardised targets, MSE, inverse transform for validation MAE and test |
| Raw m07 fallback | Outer-training majority | StandardScaler and unweighted logistic, C=1 via alpha=1 in sklearn 1.10, max_iter 1000 | One logit, BCEWithLogitsLoss, positive logit predicts suboptimal, validation BCE |

Refit feature pipelines on all outer training rows after selection. CNN scaling and fitting exclude
the validation subjects. No augmentation, imputation, pretraining or test-informed thresholds.
Every fold starts from PyTorch default random initialisation with seed 3103 + fold index.

| Stage | Tensor shape |
|---|---|
| Observed-time linear interpolation, channel scaling, transpose | B × C × 128 |
| Conv1d kernel 5 padding 2, ReLU | B × 32 × 128 |
| MaxPool1d stride 2 | B × 32 × 64 |
| Conv1d kernel 3 padding 1, ReLU | B × 64 × 64 |
| Global temporal mean, linear projection | B × 64 → B × 1 |

Parameter count 160C + 6305. Adam lr 0.001, weight decay zero, batch 16, CPU.
Add 0.0001 × sum of squares of trainable non-bias weights to the training objective.
Validation excludes the penalty. Restore the last checkpoint that improved the selection
metric by more than 0.0001. Stop after ten consecutive misses or 100 epochs.
A non-finite loss or missing prediction invalidates the fold and prevents completed publication.

## Interpretation

Use recording-weighted pooled MAE and all five held-out fold MAEs. Bootstrap 2,000 paired
subject draws with replacement at seed 3103, retaining every recording each time a cluster
is sampled. Use the 2.5th and 97.5th percentiles. Predictions remain fixed, so retraining
and split variability are outside the interval. Compare paired differences and report losses.
Fallback Macro-F1 averages both classes. No predicted support gives zero precision and F1.
Zero actual support gives unavailable recall and support zero. Report valid bootstrap counts,
confusion with true rows, coverage and failed predictions. Report exclusions before eligibility.
Review large errors locally. A small point difference cannot establish superiority.

The raw m07 mapping is fixed for this snapshot. External generalisation remains unknown. See DATA_SHEET.md,
P2_BENCHMARK_REPORT.md and REPRODUCTION.md. P2 owns verification before reuse.
