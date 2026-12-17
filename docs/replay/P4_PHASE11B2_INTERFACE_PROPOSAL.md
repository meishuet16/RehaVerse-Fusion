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
provenance. Report the longest observed interval separately. Numeric duration
is nullable for PARTIAL and UNAVAILABLE. ESTIMATED includes an estimate and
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

## Draft group message

P4 has completed the synthetic comparison and the isolated SQLite/HTTP
integration. M4 is the preferred research candidate, but coverage and false
pauses still miss our targets, so the production default stays unchanged.
P1, could you confirm server-verified recording provenance, independent
attempt cadence and an authorized partial-save path? P1/P3, could you confirm
the versioned display projection and original per-slot quality evidence?
P3, any reduced-feature priority path needs its own version and evaluation.
The attached proposal outlines the fields and compatibility rules. Please
review the affected boundaries before we change shared contracts.
