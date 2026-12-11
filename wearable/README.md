# wearable/ — Apple Watch workspace (gated extension, owner P3)

**Status: GATED — not started.** The feasibility go/no-go decision is due on
**21 December 2026**. Nothing in this folder is part of the core system, and the
webcam-only workflow must never depend on it.

## Proposed approach (subject to the gate)

| Item | Proposal |
|---|---|
| Hardware | Apple Watch SE + paired iPhone (availability to be confirmed) |
| Languages / frameworks | Swift, SwiftUI, Core Motion (processed device motion), workout session for background capture |
| Transfer | WatchConnectivity `transferFile(_:metadata:)` — buffered file transfer after capture, not real-time streaming |
| Pairing | Matching session identifiers created by the RehaVerse session; original device timestamps preserved |
| Synchronisation | Separate monotonic watch clock; calibrated transform + independent validation (DTW is not clock sync) |
| Acceptance (A6, conditional) | p95 absolute sync error ≤ 100 ms on accepted pairs; acceptance ≥ 75 %; matched camera-only vs Watch-only vs fused |
| Fallback | `WATCH_MISSING` / `WATCH_UNSYNCED` / `WATCH_TRANSFER_FAILED` → camera-only analysis with a banner; never fabricated fused values |

## Feasibility checklist (for the 21 Dec decision)

- [ ] Device and developer account access confirmed
- [ ] Sample-rate and timestamp behaviour measured on the real device
- [ ] Buffered transfer of a test file demonstrated
- [ ] Clock-offset estimation method chosen and validated
- [ ] Privacy: sensor files treated like movement data (retention, deletion)
- [ ] Written go/no-go recorded in `docs/decisions/`

Backend integration point (if approved): `POST /api/v1/sessions/{id}/watch-import`,
behind a feature flag that is **off** by default (`feature_watch_import` in backend config).

Do not add a watchOS project here until the gate passes.
