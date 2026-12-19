# P1 quality-gate calibration (synthetic, config quality-p3-v0.3-draft)

Owner: P1 Wong Jia Hui. Implements P1 requirements §6 and test P1-T04. Script: `calibrate_gate.py`, raw numbers: `calibration_results.json`. Run: `cd backend && PYTHONPATH=. python ../docs/experiments/p1/calibrate_gate.py out.json`.

## What this is, and what it is not
Synthetic logic and sensitivity evidence only. No participant recording and no real camera data were used, so these numbers say nothing about real-world accuracy and must not be quoted as empirical findings. Real-capture calibration is still open (needs the approved adult protocol and the webcam PoC).

## Method
- 600 fixtures (seed 2026), 1 to 3 repetitions of a 90 degree arm raise at 30 fps. Each frame is good, degraded (low visibility, large landmark error), missing, or out of frame, scattered or in bursts.
- Ground truth does not use the gate's visibility rule. A slot is trustworthy if the observed arm angle is within 10 degrees of the known true angle; missing and out-of-frame slots are not trustworthy. A fixture is VALID if at least 80% of slots are trustworthy, there are at least 30 slots and no trusted gap exceeds 250 ms. The 80% and 250 ms values are shared with the gate, so this label is not fully independent of the protocol defaults.
- Baseline is "always score": every fixture is assessed.

## Results
| Rule | Invalid input assessed | Valid input rejected | Coverage of valid |
|---|---|---|---|
| Always score | 232 of 232 | 0 of 368 | 100% |
| Gate, default (ratio 0.80, visibility 0.5) | **0 of 232** | 73 of 368 | 80% (295 of 368) |
| Gate (ratio 0.80, visibility 0.4) | 2 of 232 | 26 of 368 | 93% |
| Gate (ratio 0.70, visibility 0.5) | 23 of 232 | 24 of 368 | 93% |

Full 7 by 5 grid (ratio 0.60 to 0.95, visibility 0.3 to 0.7) is in `calibration_results.json`.

Protocol fixtures (all as expected): 61/61 assessable; 45/61 rejected (LOW_USABLE_RATIO, LONG_UNOBSERVED_GAP); 80 of 100 exactly 80% assessable (boundary meets ratio); empty sequence rejected (EMPTY_SEQUENCE).

## Decision (provisional)
Keep the default configuration (ratio 0.80, visibility 0.5, 250 ms gap, 30 samples) for now. This is a provisional policy choice, not a validated threshold selection.

How to read the results: the ground-truth label reuses the gate's 0.80 ratio and 250 ms gap, so the zero false accepts at ratio 0.80 and the 23 admitted at 0.70 are partly built into the label. This run is a synthetic sensitivity and consistency check. It shows the gate behaves as designed on these fixtures and how the trade-off moves when a threshold changes. It does not show that 0.80 is safer than 0.70, or better than 0.85 to 0.95, which also admit no invalid fixtures here at the cost of more valid rejections (see the grid). The rejection counts also depend on my noise model.

Why keep the default meanwhile: it is the protocol default, and a retake request is cheaper than a false assessment. Confirmation from P3 (owner of the validator) and calibration on real approved captures, separate from the acceptance runs, are still needed before the threshold is treated as chosen. Reconsider visibility 0.4 only if real capture shows too many rejections. No change to P3 code is needed.

## Open
- Real approved capture is needed before any claim about viewpoint or tracking-noise sensitivity.
- Freeze the config version before the A1/A2 acceptance runs.
- Rejected analyses must omit fuzzy priority (already covered by backend tests; re-verify end to end in the PoC).
