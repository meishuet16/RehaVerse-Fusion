> Current update: Phase10.10 (13 December2026), see [verification](P4_PHASE10_10_VERIFICATION.md) and [individual coverage](P4_PHASE10_10_COVERAGE.csv). Earlier counts, adapter v1 behavior and reports below are historical; bound adapter v2 rejects raw PreparedPair. Default pause remains unchanged. No real acceptance or production readiness implied.

# P4 Design Report contribution — independent replay and human review

Loh Su Ting · 12 December 2026 · code 29ad241 · synthetic evidence only.
This concise contribution is for inclusion in the group 6–10 page Design Report,
not a completed group submission or approved production interface.

## Representation and algorithms
P3 supplies bilateral angles, original frame IDs/timestamps, quality masks,
reference excursions and feature/coordinate/pipeline versions. P4 preserves original
observations and validates bindings; it does not duplicate geometry or quality gates.
DTW uses mean absolute angle distance and deterministic diagonal/vertical/horizontal
ties. D(i,j)=distance(i,j)+min(D(i-1,j-1),D(i-1,j),D(i,j-1)). Backtracking retains
original IDs. Timestamp selection caps each side at 300 points (90,000 cells),
checking original coverage first. Default missing policy is reject. Explicit internal
exclude reports partial coverage; incomplete original endpoints are not display-ready.
The provisional 250 ms observation gap is uncalibrated and awaits owner approval.

Pause is measured before alignment on original timestamps. Interior progress uses
supplied reference excursion; all channels must satisfy the provisional 5 deg/s
velocity bound, intervals at least 300 ms, and valid consecutive observations.
Longest interior interval is reported, not a sum. Missing data withholds duration.
The original mode preserves independent durations; phase mode follows mapped samples.
Both difference plots show supplied DTW-paired values. An original attempt-time axis
is not a same-time unwarped comparison. No recovery or correctness score is inferred.

```mermaid
flowchart TD
  S[Authorised original inputs: P1 and P3] --> V[P4 validation and coverage]
  V --> O[Original-time pause and replay]
  V --> D[DTW path and phase replay]
  O --> H[Explainable comparison and human review]
  D --> H
```

## Evidence and state semantics
Executed synthetic inputs contain 61 reference samples (2.000 s) and 106 paused
samples (3.500 s). DTW raw cost is zero; original pause is 1500 ms. This reproduces
Appendix B, not real-camera accuracy or final A4 acceptance. Fresh experiment JSON,
input hashes and actual screenshots accompany this contribution.
Ready requires valid original observations, compatible complete alignment, measured
pause and markers for a positive pause. Missing mandatory parts require incomplete;
rejected carries no replay data. Optional differences/evidence remain unavailable.
Review notes/corrections/dismissals retain originals and source references. Harness
identities, receipts and history are simulated; real authorisation and DB writes
are not verified. Default frontend: 142 pass / 1 Overview timeout. Two-worker full:
256 backend,143 frontend,9 cross-module,9 ML pass;2 opt-in live skips.

## Integration and limitations
P1 must supply authenticated actor/assignment, saved retrieval, immutable identity/
reference binding, approved DTO/routing, atomic review revisions/idempotency,
persistence/restart and linked deletion. P3 must supply approved angles, masks,
continuity policy, landmark projection/edges, excursions and fuzzy/source references.
All shared shapes/configs remain proposals. C0 and A1/A7 are blocked; A2 is partial,
A4 synthetic only; A3/A5 results and A6/A8 gate decisions remain with their owners.
Next steps after owner approval: map approved producers, implement authorised service
adapters, execute real temp-domain-DB/auth/restart/deletion tests and integrated
acceptance. No optional 3D, production integration or final release in this phase.
Sources: submitted Proposal sections2–3,6–8 and AppendixA/B; lecturer sections4–8;
requirements v0.2. Codex assistance disclosed; Loh Su Ting must verify/explain and
confirm permitted use. No submission, teammate approval or external message implied.
