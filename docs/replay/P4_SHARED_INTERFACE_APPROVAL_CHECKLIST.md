# Shared interface approval checklist

Baseline `4fd6c55`. The authoritative status is
[OPEN_INTERFACE_DECISIONS](../decisions/OPEN_INTERFACE_DECISIONS.md).
All recommendations below await the named owners. No approval is recorded by
this document. Record the decision, approver names, date, version and evidence
in the shared decision log after agreement.

| ID and owners | Current implementation and incompatibility | Proposed resolution for discussion | Regression evidence to review |
|---|---|---|---|
| D-01 P3/P4 | P3 PreparedPair supplies per-side reference excursions; pause needs these and original attempt timing. Draft signature lacks reference facts. | Use bound P3 outputs with reference revision, side order and config version. Keep original-time measurement in P4. | `test_perception_integration.py`, `test_phase03_pause.py` |
| D-02 P1/P3/P4 | Shared FeatureResult and scalar PauseResult lack full per-side and interval provenance. Private result retains more. | Agree versioned fields for both side excursions, absolute/relative lean and all pause intervals with null and status semantics. Preserve scalar compatibility explicitly. | `test_phase10_10_binding.py`, `p4-original-phase06.test.tsx` |
| D-03 P1/P3/P4 | Quality mask indexes received positions; original frame IDs may be sparse. Draft permits equal timestamps, P4 rejects them. Gap bound 250 ms is provisional. | Agree timestamp validation, original ID mapping, expected slots, denominator, explicit gaps and partial coverage. Keep fail-closed until agreed. | `test_phase10_10_binding.py`, `test_phase10_1_hardening.py`, `p4-hardening-phase10-1.test.tsx` |
| D-04 P1/P3/P4 | P3 computes absolute and reference-relative lean with a supplied vertical. Default vertical is null. Shared field is ambiguous. | Specify separate fields and calibrated profile provenance. Decide which enters fuzzy rules. | `test_perception.py`, `test_perception_integration.py` |
| D-05 all | Synthetic landmark fixtures and private test helpers exist. Approval of common geometry and both exercise views is unrecorded. | Review fixture manifest, joint map, masks, timing and expected results together. Version approved fixtures. | `fixtures/README.md`, `test_perception_integration.py` |
| D-06 P1 and page owners | Canonical paths exist. Sessions and MotionMirror lack saved selection wiring. | Agree route/query shape and loading, logout and denied behaviour. Resolve identifiers through authorised services. | `p4-saved-phase08.test.tsx`, `p4-request.test.ts`; add actual navigation tests |
| D-07 all | Pydantic source, JSON Schema export and TS view exist. Shared schema remains DRAFT; private P4 types are not wire formats. | Approve versioned replay/review DTOs and error envelopes. Update source, generated schema and TS together after approval. | `scripts/export_contract_schemas.py --check`, `frontend/tests/contracts.test.ts` |
| D-08 P1/P4 | Browser demo auth and private review/read policies exist. No server actor or assignment service. | Agree server session mechanism, ownership/assignment, 401 and consistent 403/404 concealment, and review disclosure policy. | `test_phase08_saved_policy.py`, `test_review_domain.py`; add real access tests |

Also obtain P1/P3 approval for world-to-display projection, joint edges,
orientation, visibility and calibration. The private display space is 0–100.
Confirm persistence, transaction and linked deletion with P1/P4 before writing
domain migrations. Review changes to shared contracts with every affected owner.
Tests listed above are existing coverage, not proof of production acceptance.

## Decision review record

All eight decisions remain unapproved. The proposed resolutions above are
reflected in the isolated [C0 candidate](../contracts/SHARED_INTERFACE_CONTRACT_V1_CANDIDATE.md).
P1 records each owner's actual decision and date in the shared decision log.
The following impact and migration notes are for review.

| ID | Rationale and compatibility impact | Migration and approval owner |
|---|---|---|
| D-01 | Bind pause to actual P3 features and original time. Existing private adapter already provides this. | P3/P4 approve the bound input; no algorithm change. Adapt callers after approval. |
| D-02 | Full intervals and per-side values preserve evidence. Scalar fields alone lose detail. | P1/P3/P4 approve versioned additions and explicit scalar mapping. Migrate stored results only with provenance. |
| D-03 | Positional masks need an ID vector to prevent sparse-ID mistakes. Strict times reject some draft inputs. | P1/P3/P4 approve slot and gap policy. Reject ambiguous old data; do not renumber it. |
| D-04 | Separate absolute and relative lean to avoid changing fuzzy meaning. | P3/P1/P4 approve calibrated profile and rule input. Version changes to persisted features. |
| D-05 | Common landmarks verify geometry across modules. Existing synthetic tests are not acceptance. | All owners approve manifest and expected results. Add versioned fixtures without replacing historical evidence. |
| D-06 | Saved selection must identify a real authorized resource. Current base paths remain. | P1 with P4 approve route/query and navigation tests. No DB migration needed. |
| D-07 | Generated schema and types prevent drift. Candidate wire fields differ from active draft. | P1 coordinates all producers/consumers. Approve version and rollout before updating active models or storage. |
| D-08 | Server actor and assignment prevent client role spoofing. Browser demo is insufficient. | P1/P4 approve access and concealment; P2 reviews evaluator access. New P1-owned migrations and real auth tests required. |
