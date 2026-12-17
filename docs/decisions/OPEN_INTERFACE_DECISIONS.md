# Shared interface decisions

The requester confirmed the shared v1 contract as the team integration baseline
on 17 December 2026. Individual owner sign-offs were not supplied. The canonical
specification is [shared contract v1](../contracts/SHARED_INTERFACE_CONTRACT_V1.md).
P1 coordinates implementation and records change requests with affected owners.
Confirmation does not imply that production endpoints or migrations exist.

| ID | Decision | Owners | Status |
|---|---|---|---|
| D-01 | Pause uses original time and bound reference excursions. | P3, P4 | CONFIRMED |
| D-02 | Versioned bilateral features, separate absolute and relative lean, and full pause intervals. | P1, P3, P4 | CONFIRMED |
| D-03 | Strict original ID and time ordering, received-position masks and explicit gaps. | P1, P3, P4 | CONFIRMED |
| D-04 | Calibrated absolute lean for default fuzzy input and separate relative lean. | P1, P3, P4 | CONFIRMED |
| D-05 | Versioned deterministic landmark fixtures with expected results. | All | CONFIRMED |
| D-06 | Session and review routes and selection parameters in shared v1. | P1, page owners | CONFIRMED |
| D-07 | Pydantic source with generated JSON Schema and TypeScript. | All | CONFIRMED |
| D-08 | Server actor and resource authorization, 401 without identity and 404 for concealed resources. | P1, P4 | CONFIRMED |

The shared contract defines the fields and API behaviour. P1 coordinates
implementation checks with the owners listed above. Changes to the shared
contract require coordination with affected owners.

## Verification by decision

| ID | Checks |
|---|---|
| D-01 | `backend/tests/replay/test_perception_integration.py`, `test_phase03_pause.py` |
| D-02 | `backend/tests/replay/test_phase10_10_binding.py`, `frontend/tests/p4-original-phase06.test.tsx` |
| D-03 | `backend/tests/replay/test_phase10_1_hardening.py`, `frontend/tests/p4-hardening-phase10-1.test.tsx` |
| D-04 | `backend/tests/test_perception.py` and calibration rejection tests |
| D-05 | `fixtures/README.md` and shared producer-consumer tests |
| D-06 | `frontend/tests/p4-saved-phase08.test.tsx`, `p4-request.test.ts` |
| D-07 | `scripts/export_shared_contract.py --check` and `tests/contracts/test_shared_contract_v1.py` |
| D-08 | `backend/tests/test_review_domain.py` and `backend/tests/replay/test_phase08_saved_policy.py` |

Production access, projection, persistence and navigation still require
integrated tests. The listed synthetic checks do not establish those services.

## Other technical defaults awaiting review introduced in Phase 0

| Default | Where | Why | Needs |
|---|---|---|---|
| TypeScript pinned to 6.0 (not 7.0) | `frontend/package.json` | `typescript-eslint` 8.75 supports < 6.1 | Revisit when supported |
| Raw `sqlite3` + SQL migrations (no ORM) | `backend/app/db` | Small, transparent, no extra dependency | P1 approval |
| WAL journal mode | `Database.connect` | Safe concurrent reads | P1 approval |
| Vite proxy `/api` → `:8000` | `vite.config.ts` | Same-origin in development | — |
| Auto-migrate at startup in development | `REHAVERSE_AUTO_MIGRATE` | Convenience | Disable for release rehearsal? |
| Fonts bundled locally (Inter, Manrope) | `@fontsource-variable/*` | No external requests | — |
| `lucide-react` icons | frontend | Consistent, tree-shaken icon set | — |
