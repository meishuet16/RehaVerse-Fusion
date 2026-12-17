# P4 Phase 11B-2 — Cross-module interface proposal

This is a proposal for affected owners to review. The formal Shared Interface
Contract v1 remains unchanged. P4 retains the existing production pause
algorithm. The research candidates require further calibration and approval.

## Evidence and ownership

P1 owns session persistence, authorization, immutable analysis/reference
binding and lifecycle. Supply independently captured attempt FPS and the
original expected slot schedule with source and clock metadata. Preserve
original frame IDs, timestamps and quality flags. Provide server-verified
recording provenance and an approved, versioned projection and joint mapping
with coordinate and mirroring conventions. P4 consumes and validates these
values. P3 owns quality eligibility and should expose the original per-slot
quality decision and reason, including unobserved and rejected slots. P4
must apply the original quality decision before any reconstruction.

The current contract exposes MEASURED and UNAVAILABLE pause results. Propose
an explicitly versioned extension for PARTIAL and ESTIMATED. Preserve the
existing meanings for v1 readers. Negotiate a new schema version or an
optional negotiated extension before emitting the new statuses to clients.
Never silently map an estimated or partial result to MEASURED.

## Proposed fields and validation

Bind each result to session, analysis, exercise, reference ID and revision,
algorithm version and timebase version. Preserve observed and estimated
intervals with original frame IDs, timestamps and an explicit estimated mask.
Include unresolved gap intervals, reason codes, quality decision and schedule
provenance. Report the longest observed interval separately. Full-sequence numeric duration
must be null for PARTIAL and UNAVAILABLE. ESTIMATED includes an estimate and
its supporting mask. MEASURED requires contiguous eligible observed evidence.
The values describe evidence provenance, not calibrated probabilities.

Example conceptual payload, pending owner agreement

    {
      "version": "pause-evidence-proposal-v1",
      "status": "PARTIAL",
      "duration_ms": null,
      "longest_observed_ms": 320,
      "observed_intervals": [
        {"first_frame_id": 41, "last_frame_id": 51, "start_ms": 1367, "end_ms": 1687}
      ],
      "estimated_intervals": [],
      "unresolved_gaps": [
        {"start_ms": 1687, "end_ms": 1854, "reason": "MISSING_OBSERVATIONS"}
      ],
      "reason_codes": ["UNRESOLVED_GAP"]
    }

The enclosing analysis supplies immutable identity and source metadata. Validate
monotonic timestamps and IDs, interval bounds and disjointness, quality masks,
coverage against the expected schedule, and exact binding to the saved
reference revision. Estimated points may only span permitted short gaps with
eligible surrounding evidence. Never infer a hold through hidden motion.
Validation must reject inconsistent statuses and durations.

## Partial Save

P1 can expose an explicitly authorized partial-save operation or eligibility
state after an analysis exists. Keep partial evidence distinct from a fully
analysed and saved session, preserve the immutable snapshot and record why
it is incomplete. Do not bypass the existing save state machine or replace
missing duration with zero. P3 must approve any reduced-feature fuzzy reasoning
path and version and evaluate it independently. Until then incomplete evidence
must not produce a complete fuzzy priority. P4 renders the status and evidence
without fabricating duration.

## Migration and tests

Keep v1 consumers on v1 until a version is negotiated. Retain old snapshots
and algorithm identifiers; do not rewrite historical measurements. A future
migration must define defaults, reader compatibility, rollback and explicit
handling of absent cadence metadata. Test both exercise categories, differing
capture rates, irregular timestamps, missing and duplicate IDs, long gaps,
hidden motion, failed quality gates, partial save and reload, replay binding,
review authorization and backward-compatible readers. P1 and P3 own approval
of their respective contracts. P4 owns the mapping and regression suite.

## Final recommendation pending affected-owner approval

[Evidence at 05c7605](https://github.com/meishuet16/RehaVerse-Fusion/blob/05c7605/docs/replay/P4_M6.md)
supports M6-C for review only. Freeze 59cb8a8 uses k=4, 100–250 ms bounds,
under 5% consecutive missing slots, 300 ms windows and holds, 0.8 deg/s
slope and 1.5 deg range. Estimated holds require 300 ms independent support
and at most 20% exposed duration. On 416 fresh cases M6-C produced 245/378
eligible numeric results versus 223 for M4. False positives fell from two
to one, positive abstentions from 191 to 168. MAE increased from 137 to
156 ms. Useful partial cases fell from 114 to 97. Hidden motion remains
ambiguous. Stop tuning and retain strict production until reviewed.

P1 should bind requested FPS separately from actual monotonic timestamps,
slot IDs, schedule origin/version and clock units. Validate consent and
recording provenance server-side for both sequences. Enforce save eligibility
independently of completeness, with explicit user consent, original gate pass,
authorization, retention expiry and cascading deletion. Show Incomplete in
history and on reload. Keep failed quality or revoked access ineligible.

P3 should supply expected/absent/invalid/valid slot states with reasons,
required bilateral joints, landmark indices, projection version, edges and
coordinate transform. Withhold complete fuzzy priority when evidence is
missing. Exclude estimates from reasoning until separately validated and
approved. P4 will render observed, estimated and unresolved spans separately,
preserve original IDs, label partial lower bounds and regression-test status,
identity, timing, replay, access and deletion across versions. UNAVAILABLE
means insufficient trustworthy evidence even for a local interval. PARTIAL
requires local evidence but cannot establish the global maximum. ESTIMATED
identifies a full result relying on reconstruction. MEASURED uses observations
only. A complete measured zero requires assessable evidence.

## Draft group message

M6-C improved eligible coverage from 59.0% to 64.8% but missed 85%, so we
will keep the production default. Can P1 confirm verified provenance, attempt
timing and authorized incomplete saves with retention and deletion? Can P3
confirm slot quality, projection and joint mapping, and withhold complete
priority when required evidence is missing? P4 will distinguish observed,
estimated and partial evidence after version approval.
