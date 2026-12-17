# P1 contribution note — backend core (17 December 2026)

Responsible member: Wong Jia Hui (P1). Branch: `feat/p1-backend-core`.

## Scope

- Migrations 0002–0004 and a migration runner that handles triggers.
- Local accounts, scrypt password hashes, server-side cookie sessions, `CurrentActorDep`.
- Reference revisions with supervisor approval and immutability.
- Session create/list/detail with owner and assigned-supervisor access, retry keys.
- `/analyse` orchestrator over the existing P3 and P4 services; immutable snapshots.
- Atomic idempotent save, linked deletion, request size and sequence bounds.
- API tests on synthetic inputs only.

No changes to `frontend/`, or to the implementation or tests of P2, P3 or P4 modules.

## Verify

```bash
cd backend && .venv/bin/python -m pytest
```

From the repository root:

```bash
backend/.venv/bin/python -m pytest tests
```

## Findings for the team

1. **A single unusable frame blocks saving.** P3's gate accepts 80% usable frames, but P4's
   pause measurement returns `UNAVAILABLE` if any received frame is missing, and priority
   needs a measured pause. Such an attempt ends as `ANALYSIS_INCOMPLETE` and cannot be saved
   (`test_exactly_80_percent_passes_the_ratio`). Real webcam captures will often hit this.
   Needs a P1/P3/P4 decision on missing-frame policy.
2. **`/replay` is off by default.** P4's `test_phase08_saved_policy.py` asserts that no replay
   endpoint is exposed. The route is implemented and tested behind
   `REHAVERSE_FEATURE_SAVED_REPLAY`; enabling it by default needs P4's confirmation of the
   browser DTO and an update to that test.
3. **Shared v1 has no frame-rate field.** P3 requires a verified cadence for camera input, so
   the backend takes `capture_fps` from the approved reference's capture profile. P3 should
   confirm this or add the field to the shared contract.

## Not done

- Review endpoints (P4), benchmark route registration, frontend integration.
- Unsaved-session expiry and 30-day retention cleanup.
- Quality gate calibration on approved recordings; all evidence here is synthetic.
- Real camera end-to-end run (A1/A2/A7 acceptance evidence).
