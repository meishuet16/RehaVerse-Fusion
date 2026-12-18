# Phase D · UI-PRMD m07 · local evaluation

See [Phase C](PHASE_C.md) for the fallback decision, eligibility and commands. This
evaluation supersedes the planned evaluation step there. Regression is blocked by
KIMORE linkage. No regression estimates or P3 rule outcomes were generated.

## Reproduce without training

Use the original protected ml/artifacts tree on the execution machine, with the
Phase C Python environment. From ml run

```powershell
.venv/Scripts/python scripts/evaluate_m07.py
.venv/Scripts/python scripts/report_m07.py
```

The first command checks the original seal, every artifact including fitted scaler
states, exact configuration files, clean training commit and source digest, split
and population. It writes D-m07-evaluation-v1.json only under artifacts. Repetition
compares against the existing file. A fresh training run has different provenance
and cannot replace this snapshot. The second command renders the protected
D-m07-evaluation-v1.report.md. Keep both local. No publication grant exists.

| Artifact | SHA-256 on execution machine |
|---|---|
| Evaluation | 37603beabec68121fac4fe23e711148887ebdd395a0c4f6338f4cfd4e0bca565 |
| Local report | 98bb3aa16763cbe65976187e4e20555190be1504ffe4d1f065d3c14343824779 |

## Reading the private report

Pool the 200 out-of-fold rows per model. Compare majority (ties to correct),
fixed logistic regression and scratch CNN. Accuracy counts all exact matches.
Macro-F1 averages class F1 equally. Precision uses predicted counts and recall
uses actual support. Undefined precision is zero. Undefined recall stays missing.
Confusion rows are actual correct/suboptimal, columns predicted in that order.
Divide upper-right false flags by 100 correct episodes and lower-left misses by
100 suboptimal episodes. Inspect errors shared by both learned models versus
errors unique to each. The private JSON retains individual and fold summaries.

The evaluator independently checks confusion and Macro-F1 against scikit-learn.
All three paired Macro-F1 contrasts, class recalls, accuracy and Macro-F1 use
the same 2,000 draws of ten people with replacement (seed 3103), preserving all
episodes and repeated selections. Report two-sided percentile 95% intervals.
A difference interval spanning zero leaves the ordering uncertain. No significance
tests or model reselection. Each fold contains two people. Large changes in a
fold may reflect individual movement patterns or acquisition conditions. Only
ten independent participant clusters constrain uncertainty. Fixed predictions
exclude training-seed and split variation. Balanced scripted labels in healthy
volunteers cannot establish real-world prevalence, error subtype or clinical benefit.

## P3 handoff · issue #35

Use the [B3 reconstruction notes](HANDOFF.md) and [current A5 snapshot](phase_c_readiness.json).
Recreate the subject manifest locally with the Phase C inventory, make-folds and
check-folds commands. Use the current source-unit fingerprint and split hash.
Keep participant keys local. Match 200 episodes before comparing methods. If any
geometry-based exclusion changes eligibility, document and reconcile before using
a shared split. The position and paired file hashes have distinct purposes.

Christ owns confirmation of the author rotation convention versus the paper,
scale, +Y vertical, shoulder and elbow endpoints and valid-frame rules.
Proposed features use active upper arm versus chest-to-waist, P95 minus P05
excursion, nonnegative reference deficit and P95 absolute torso tilt. Keep
Table 4 sides, nominal 30 Hz, Medium/High as flag and pause excluded.
Use identical episodes, participant folds, training-only correct reference,
features and tuning budgets for fuzzy and crisp. Freeze both configurations
before testing. P3 confirmation and actual outputs remain pending.
