# P4 Phase 10.12B verification

Status **INTEGRATION_PENDING**. The P4 service boundary, typed route factory and
isolated tests are implemented. Production routes remain unregistered.

## Implementation

`app.review.service` orchestrates the existing immutable domain planner and audit
projection through a `ReviewBackend` that P1 must supply. It resolves the actor and
rechecks resource access inside the transaction before reading history or a
stored receipt. Only assigned supervisors may submit. Trainees may read their
own sessions with P1-controlled event visibility. The service checks the saved
analysis, approved reference revision and exercise binding.

`app.review.router.create_review_router` uses the canonical shared-v1 request,
history and receipt models and the existing response/error envelopes. P1 may
mount the factory under `/api/v1` after supplying the real backend dependency.
The default dependency returns 503. The canonical `contracts.shared.v1.models`
package must be importable in the deployment, for example by launching from the
repository root with the backend app directory configured. No production
authentication, storage, migration or router registration was added.

## P1 integration requirements

- Resolve credentials on the server and recheck current ownership or supervisor
  assignment inside each consistent transaction. Conceal inaccessible or deleted
  resources with 404. Supply the exact immutable analysis and approved reference
  binding, complete ordered history, current revision, pseudonyms and authorized
  trainee event visibility. Confirm whether the revision count may be disclosed
  to trainees when events are withheld.
- Serialize writes before authorization and history reads, or provide equivalent
  serializable semantics with retry. Compare the expected revision, append the
  event and persist the receipt atomically. Enforce unique event/revision and
  actor/operation/session/key constraints. Commit before returning success and
  roll back on any failure, including commit failure.
- Persist the receipt fingerprint and original server-generated metadata so a
  same-key retry returns the committed receipt. Map storage failures to
  `ReviewStoreUnavailable` and conditional conflicts to `ReviewStoreConflict`.
- P1's linked deletion must remove review events and idempotency receipts with
  the session/analysis in the approved transaction. Preserve shared approved
  references. Confirm privacy and retention with the proposal and verify real
  deletion, restart and concurrent writes before acceptance.

The submitted *SCSE3103 Cognitive Computing Proposal - NextLevel*, A7/O6
(page 5) and privacy discussion (page 8), calls for authorized review, source
traceability, correction or dismissal, raw video off by default, separate ID
keys, and linked deletion. It specifies eligible withdrawal or deletion within
30 days after assessment, subject to the approved protocol. These requirements
remain live acceptance checks for P1 integration.

## Checks on 17 December 2026

| Check | Result |
|---|---|
| Backend `python -m pytest tests/review/test_review_service_api.py tests/test_review_domain.py -q` | 43 passed |
| Backend `python -m pytest -q` | 386 passed |
| Root `python -m pytest tests/contracts/test_shared_contract_v1.py -q` | 20 passed |
| Ruff check and format for changed Python files | Passed |
| `python scripts/export_shared_contract.py --check` | Current |

The HTTP tests use isolated, copy-on-write transaction doubles. They cover
notes, corrections, dismissals, evidence preservation, access and concealment,
binding failures, retries, conflicting payloads, stale revisions, simulated
rollback and concurrent requests. The production application still returns 404
for the unregistered route. No real database, authorization, restart, concurrent
write or linked deletion acceptance is claimed.
