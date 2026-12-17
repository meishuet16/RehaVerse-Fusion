# C0 compatibility and verification

Baseline main `4fd6c55`. Shared contract status CONFIRMED by the requester. P4 remains
INTEGRATION_PENDING. The lecturer's instruction §8 and proposal Appendix C
require disclosure of permitted AI use and student verification. The local
requirements v0.2 audit, defaults and member handoffs are design guidance.
The instruction and submitted proposal take precedence. No permission to
collect human data or freeze interfaces is inferred.

## Findings from source

| Boundary | Existing behaviour | Integration action |
|---|---|---|
| Pydantic and TS | Active schema version 1.0 is draft. The TS test checks version and exercise IDs only. | Generate shared types from the Pydantic source. Do not replace the active types. |
| Timing | Active PoseSequence accepts equal timestamps. P4 requires strict increase. | Shared v1 rejects equal times and binds masks to received IDs. Agree a migration policy for old data. |
| Quality | P3 counts missing cadence slots separately from the received-position mask. | Retain original IDs and explicit gap metadata. Agree slot denominator and cadence policy before deployment. |
| Alignment | Internal DTW reports FULLY_OBSERVED or PARTIAL and original frame pairs. Active AlignmentStep uses ambiguous indices. | The shared contract maps FULLY_OBSERVED to AVAILABLE. Preserve original IDs and reject unknown pairs. |
| Pause | P4 retains all intervals internally. Active PauseResult stores only scalar duration and longest endpoints. | The shared contract carries intervals and versions. Preserve null for unavailable. P3 fuzzy consumes the real scalar result. |
| Review | Private planner checks trusted context and history. Active ReviewEvent lacks revision and idempotency receipt. | The shared contract separates command, committed receipt and history. Map only after P1 agrees transaction and access semantics. |
| Auth and storage | Browser demo sign-in is local. Server actor dependency, domain tables and review routes are absent. SQLite supports transactions. | P1 must implement real authorization and numbered migrations. No shared model grants access. |
| API and UI | Router registers health and exercise catalogue. Saved consumer validates a private view. Session list is empty. | Shared routes require P1 registration and real services. Build approved display projection and decoder before browser use. |

The active runtime schema and confirmed shared contract are intentionally different. The shared contract
contains world landmarks for authorised server interchange. Browser payload
minimisation and a projection contract remain open. Shared contract schema validation
does not verify authenticity, approval, authorization or cross-field invariants
in TypeScript. Python validators cover additional relationships. Implement a
runtime decoder for the browser before production use.

## Actual checks

- `python scripts/export_shared_contract.py --check` passed.
- `python -m pytest tests/contracts -q` passed 29 tests.
- `python scripts/export_contract_schemas.py --check` and
  `python scripts/generate_synthetic_fixtures.py --check` passed.
- `ruff check` and `ruff format` passed on the shared contract Python files and test.
- From frontend, `npx tsc --ignoreConfig --noEmit --skipLibCheck --target
  es2022 ../contracts/shared/v1/shared.ts` passed. The first attempt
  without `--ignoreConfig` failed with TS5112 under TypeScript 6.
- Frontend `npm test -- --maxWorkers=2 tests/contracts.test.ts
  tests/p4-saved-phase08.test.tsx tests/p4-review-phase10.test.tsx` passed
  40 tests in 3 files.

The initial contract test exposed the internal alignment status mismatch.
The explicit mapping was corrected and the tests passed on rerun. The
cross-module contract suite also has two conditional live tests. No real
camera, server authorization, migration or production transaction was tested.
No full application suite was rerun for this isolated contract update.

## Confirmation and scope

The requester confirmed the shared contract as the team baseline. Individual
owner signatures were not supplied. P1 coordinates implementation and records
any change requests. See the [checklist](../replay/P4_SHARED_INTERFACE_APPROVAL_CHECKLIST.md)
and [roadmap](../replay/P4_C0_INTERFACE_FIRST_ROADMAP.md). No production
routes, shared active models, algorithms or 3D implementation changed.
Loh Su Ting must personally verify and explain the material under the course
AI-use policy.
