# P4 Phase 11B-2 — Pause research

Status **INTEGRATION_PENDING**. These are synthetic engineering experiments.
The production strict algorithm and its configuration remain unchanged.
No clinical validation or participant recording is claimed.

## Method

M1 is the current strict detector. M2 is the existing window detector. M3 is the
previous gap reconstruction candidate with its original defaults. M4 combines
original quality checks, short bounded reconstruction, timestamp windows and
independent segments. M5 adds bounded noise adaptation, stricter neighbouring
slope agreement and an estimated-sample limit. Window stability uses up to
eight evenly spaced observations for a median pairwise slope and angular
range checks across channels. Reconstruction uses bracketing observations
only. Missing slots without timestamps and leading or trailing gaps remain
unresolved. Original observations are unchanged.

The original quality gate requires at least 80% valid expected slots, sufficient
observed duration and coverage, and bounded temporal gaps. Interpolation cannot
increase original quality. The generator explicitly supplies expected slots;
sparse IDs alone cannot establish cadence. Gap time is bounded using the
timestamp difference between bracketing observations and their neighbouring
intervals. The configured consecutive missing ratio uses expected slots.

## Dataset and selection

The deterministic generator creates 1,000 distinct seeded synthetic trajectories,
100 per category, with both FORWARD_ARM_RAISE and SHOULDER_ABDUCTION balanced
within each split. Categories cover normal, known holds, slow motion, noise,
isolated and consecutive missing data, hidden movement, irregular timing,
mixed conditions and intentional quality rejection. Capture rates vary from
15 to 40 FPS with jitter, bilateral differences, 400/1500 ms holds and
8–18 second slow trajectories. Ground truth is generated from the trajectory
knots and hidden motion independently of the detector. Seeds and split
assignment are fixed in the generator. These are distinct seeds and generated
trajectories, with a common generation model that limits generalization.

The split is 600 development, 200 validation and 200 locked. A structured
one-factor screen on 120 development cases explores 3/5/7/10% gap ratios,
100/150/200/250 ms gaps, 100/200/300/400 ms windows and slope/range limits.
The top three candidates are evaluated on all development cases, and the
top two on validation. Frozen configurations and selection scores were
committed before locked evaluation. No locked results were used to tune them.

M4 uses 5%, 100 ms, a 300 ms window, 0.8 degrees/s slope, 1.5 degrees range
and 300 ms minimum hold. M5 uses 5%, 150 ms, a 400 ms window, the same
base slope, range and hold, with bounded noise adaptation and a 10% maximum
estimated fraction in a hold. Exact settings and selection scores are in
[the frozen configuration](evidence/P4_RESEARCH_FROZEN_CONFIG.json).

## Historical comparison

The original 30-case evaluation was reproduced against the committed evidence.
Its quality handling and scenarios differ from the new benchmark.

| Method | Numeric coverage | False | Missed | Duration MAE |
|---|---:|---:|---:|---:|
| Strict | 20% | 2 | 2 | 7826.7 ms |
| Window | 20% | 0 | 0 | 14.8 ms |
| Gap 100 ms | 60% | 4 | 4 | 2820.0 ms |
| Gap 150 ms | 60% | 4 | 4 | 2820.0 ms |
| Gap 200 ms | 73.33% | 4 | 4 | 2309.1 ms |

## Locked evaluation

| Method | Numeric / 200 | Gate coverage / 167 | Measured / estimated / partial / unavailable | False / 47 | Missed / 153 | Positive abstentions | MAE |
|---|---:|---:|---|---:|---:|---:|---:|
| M1 | 99 | 59.28% | 99 / 0 / 35 / 66 | 20 | 18 | 93 | 2074.01 ms |
| M2 | 99 | 59.28% | 99 / 0 / 0 / 101 | 0 | 22 | 93 | 190.28 ms |
| M3 | 131 | 78.44% | 99 / 32 / 15 / 54 | 27 | 18 | 68 | 1653.80 ms |
| M4 | 116 | 69.46% | 99 / 17 / 40 / 44 | 3 | 7 | 79 | 204.89 ms |
| M5 | 121 | 72.46% | 99 / 22 / 29 / 50 | 8 | 4 | 75 | 186.22 ms |

Numeric coverage uses all 200 cases. Gate coverage uses all 167 gate-passing
cases. MAE, median and p95 use numeric results only, including valid zero
durations. False and missed rates use all 47 negative and 153 positive
ground-truth cases respectively. Positive abstentions remain separate.
M4 has 86/153 missed or abstained positives; M5 has 79/153. Neither reaches
85% coverage on either denominator. M4 false rate is 6.38%, M5 is 17.02%,
both above the 5% target. M4/M5 missed numeric rates are 4.58%/2.61%.
All 20 intentional quality rejections remained rejected.

M4 median/p95 error is 76.27/950.29 ms, localization MAE 128.70 ms,
and bootstrap 95% MAE interval 147.36–273.43 ms. M5 is 76.19/751.72 ms,
118.57 ms and 142.87–228.58 ms respectively. Mean estimated sample
fractions are 0.71% and 0.82%. Mean/p95 runtime in this run was
1.02/2.47 ms for M4 and 1.24/3.07 ms for M5. Timings vary by machine.
The bootstrap resamples numeric cases and does not measure clinical uncertainty.

The all-method numeric intersection contains 99 cases. On the 113-case
M4/M5 intersection, MAE is 208.0/162.3 ms. Pairwise results for all ten pairs
are in the supplement. The full evaluation includes per-exercise, category,
severity, status and split summaries with runtime and error quantiles.

## Failure analysis and recommendation

Slow movement can look like a hold to strict adjacent-frame thresholds.
Window slope and range help distinguish sustained movement. Tracking noise
can disrupt strict holds. Consecutive missing data caused M4 to return
numeric results in only 2/20 cases. Hidden movement caused all three M4
false detections, 3/7 no-pause cases in that category. Equal endpoints
cannot establish what happened inside a gap. The development-only comparison
of constant and linear estimates found zero difference across 432 channel
samples in 161 stable bracketed gaps. Agreement cannot establish hidden truth.

Prefer M4 for further research because its false rate is lower than M5's.
Its coverage and false rate miss the target, and substantial positive
abstention remains. Keep the current production strict default. Any further
tuning requires a fresh untouched evaluation set. No candidate is approved
for production or clinical use.

## Evidence and reproduction

[Evaluation](evidence/P4_RESEARCH_EVALUATION.json) contains compact aggregate
results, and [the supplement](evidence/P4_RESEARCH_SUPPLEMENT.json) contains
pairwise comparisons and the development-only reconstruction diagnostic.
The historic [30-case evidence](evidence/P4_PHASE11B2_GAP_EXPERIMENT.json)
is preserved. Commands below run from backend with the project virtual
environment active. Python 3.13.14 was used.

    python -m app.replay.pause_gap_experiment --output ../docs/replay/evidence/P4_PHASE11B2_GAP_EXPERIMENT.json
    python -m app.replay.pause_research_benchmark --tune ../docs/replay/evidence/P4_RESEARCH_FROZEN_CONFIG.json
    python -m app.replay.pause_research_benchmark --evaluate ../docs/replay/evidence/P4_RESEARCH_FROZEN_CONFIG.json --output ../docs/replay/evidence/P4_RESEARCH_EVALUATION.json
    python -m app.replay.pause_research_supplement --config ../docs/replay/evidence/P4_RESEARCH_FROZEN_CONFIG.json --output ../docs/replay/evidence/P4_RESEARCH_SUPPLEMENT.json
    python -m pytest tests/replay/test_pause_research.py tests/replay/test_pause_research_supplement.py -q

Use a scratch output path when reproducing to preserve frozen evidence.
Evaluation timing fields naturally vary. The tuning command is provided for
reproducibility; do not tune against the locked set.
