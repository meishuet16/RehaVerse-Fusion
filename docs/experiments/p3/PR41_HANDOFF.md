# P3 evidence handoff for PR 41

Reviewed PR head d3a94380 against main 0579c10.
The review covered the interface proposal and SQLite review boundary.
P3 changes remain local. No PR approval or merge is implied.

## Producer API

- Call validate_with_evidence(sequence, exercise, config). Its quality is the existing
  QualityResult and its frames retain received position order, original frame_id,
  t_ms, valid and reason codes from the same validation pass.
- PreparedPair now includes reference_frame_evidence and attempt_frame_evidence.
  These remain present even when the pair is rejected.
- P1 may pass attempt_quality_config independently to prepare_pair. Reference and
  attempt cadence checks each use their own supplied nominal rate.
- Join a P1-supplied expected slot schedule via slot_evidence. Output distinguishes
  VALID, INVALID and ABSENT. Scheduled t_ms and actual received_t_ms remain separate
  so capture jitter is preserved. Received IDs must appear in that supplied schedule.
  Existing aggregate quality uses its legacy nominal cadence policy. The slot join
  does not re-evaluate that gate or turn absent slots into measured motion.
- Frame-level reasons include failed detection, framing, visibility/presence,
  duplicate landmarks, invalid timestamps and degenerate geometry.
  Overall rejection reasons remain in quality.reason_codes.
- PreparedPair.feature_result(pause) retains valid spatial features when pause is
  unavailable. Pause duration remains null. priorities(pause) withholds both complete
  fuzzy and crisp priorities and preserves the pause reason.
- project_sequence accepts explicit masks, continuity and a fixed versioned
  ProjectionProfile. Exported JOINT_IDS and EDGES identify the bilateral shoulders,
  elbows, wrists and hips. The caller retains the profile version with the saved
  data. Orthographic axes, fixed bounds and mirrored display are supplied explicitly.
  Actual camera profile calibration and owner acceptance are still pending.

## PR review findings

The SQLite review adapter gates review behind current session visibility,
saved complete state and a supplied server provenance verifier. This matches
the current complete-save lifecycle. P1's proposed incomplete-save extension
must also update read/review eligibility and status handling before partial
sessions can use that path. Existing rejection of incomplete review is retained.

The adapter uses the P1 transaction and review rows for history and idempotency.
Test evidence below covers local integration with synthetic sequences and a
test-only provenance decision. Real permission, camera calibration, schedule
attestation and complete playback remain separate integration dependencies.

Keep current MEASURED and UNAVAILABLE status meanings. PARTIAL and ESTIMATED
need versioned schema agreement. P3 supplies no estimated values for full fuzzy
reasoning and keeps the production pause algorithm unchanged.

## Verification

- P3 quality, slot evidence, missing pause, independent capture rate, projection
  and existing P3/P4 binding tests passed 36 tests.
- A temporary PR 41 source copy overlaid with local P3 Python code passed 28
  tests across SQLite review, live HTTP review and P3/P4 perception/binding.
- Ruff checks passed for the changed P3 Python modules.
- No real human recording or production projection profile was validated.
