# P4 interface-first integration plan

Status INTEGRATION_PENDING. Baseline main `4fd6c55`. The
[confirmed contract](../contracts/SHARED_INTERFACE_CONTRACT_V1.md) and
[approval checklist](P4_SHARED_INTERFACE_APPROVAL_CHECKLIST.md) enable parallel
integration. No phase is declared production-ready. P4 independent algorithms
through 10.10 remain complete.

| Phase | Ready independently | Isolated contract testing | Implementation checks | Production dependency |
|---|---|---|---|---|
| 10.11 MotionMirror integration | Reuse existing player, clock and renderer interfaces | Validate projected frames, original time, gaps and supplied paths | Apply D-03/05/06/07 and versioned projection | P1 navigation and P3 approved display transform |
| 10.12A Saved replay | Reuse SavedReplayConsumer and request lifecycle | Validate bound snapshots, cancellation and malformed responses | Validate D-02/03/06/07/08 and replay DTO | P1 authorized retrieval, immutable analysis and reference revision |
| 10.12B Review backend | Reuse pure review planner and audit projection | Check commands, history, retry and conflict | Validate D-07/08 and review transaction schema | P1 server actor, assignments, domain migrations and transaction repository |
| 10.12C Review frontend | Reuse controlled queue and review panel | Check receipts, draft retention, denial and stale responses | Validate D-06/07/08 and disclosure | Authorized review API, queue, actual refresh and deep links |
| Phase 11 acceptance and QA | Maintain synthetic checks and traceability | Run both exercise bindings and failure cases | A1/A2/A4/A7 evidence protocol and owner gates | Integrated capture, storage, access, projection and deletion |

## Commit sequence after prerequisites

1. Implement the confirmed shared v1 contract. P1 coordinates runtime
   adoption, generated exports and migration review. Preserve existing stored
   data and raise any incompatibility with affected owners.
2. For 10.11, connect the versioned projection to existing renderer inputs. Test
   both exercise views, original time, phase and missing gaps. Commit P4 changes
   after focused renderer and playback tests pass.
3. For 10.12A, connect the real authorized provider and selected session.
   Test identity binding, refresh, denial, deletion and stale requests. Commit
   the P4 adapter and tests after P1 supplies real services.
4. For 10.12B, connect review planning inside the P1 transaction.
   Test concurrent writes, same-key retries, changed payload, rollback,
   restart and linked deletion. Commit the P4 router and tests after verification.
5. For 10.12C, connect queue, detail, submit and refresh. Test assigned and
   unassigned supervisors, conflict and logout. Commit P4 UI integration with
   regression evidence. P1 owns route registration.
6. Run Phase 11 with actual integrated evidence and record failures, skips and
   protocol limitations. Commit the QA record and report contributions.

Use test doubles only in tests. No fake production actor, provider or database.
P1 owns optional 3D. Preserve the default pause and experimental candidate.
Raise changes to the confirmed contract with affected owners for review.
