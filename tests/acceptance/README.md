# Acceptance tests (coordinated by P4, executed by all)

Acceptance criteria A1–A8 come from the shared project specification §6. Nothing
here has been executed yet. Record each run as evidence (command, commit, fixture or
approved input, raw output, pass/fail, owner, reviewer) — failed runs included.

| ID | Criterion (summary) | Owner | Status |
|---|---|---|---|
| A1 | 10/10 camera-only runs (5 per exercise): both replays, saved summary, reviewer annotates | P1 + P4 | NOT_STARTED |
| A2 | Fault handling: camera denial, occlusion, out-of-frame, missing reference, unsupported exercise | P1 + P3 | NOT_STARTED |
| A3 | Fuzzy fixtures (LOW/MEDIUM/HIGH) + held-out fuzzy vs crisp on raw m07 | P3 | NOT_STARTED |
| A4 | Both replay modes; 1.5 s pause recovered within ±0.5 s on original timing | P4 | NOT_STARTED |
| A5 | KIMORE mean / Ridge / 1D CNN, MAE + subject-bootstrap CI (or m07 fallback) | P2 | NOT_STARTED |
| A6 | Conditional Watch sync and fusion (gate 21 Dec 2026) | P3 / P2 | GATED |
| A7 | Raw video off, unauthorised review denied, deletion clears linked records, traceable review | P1 + P4 | NOT_STARTED |
| A8 | Conditional live classifier (gate 21 Dec 2026) | P2 / P3 | GATED |

## Phase 11A live workflow tests

The table above is the historical starting status. Current preparation and blockers
are in [the Phase 11A plan](../../docs/replay/P4_PHASE11A_ACCEPTANCE_PLAN.md).
The live tests are skipped by default and never substitute for camera, restart or
database inspection evidence.

Run only against the real local application with approved disposable test
accounts and saved test sessions. Do not use participant data. Set these values
in the local environment without committing or logging credentials.

- `P4_ACCEPTANCE_LIVE=1` enables the tests.
- `P4_API_BASE` defaults to `http://127.0.0.1:8000/api/v1` and must be loopback.
- `P4_SESSION_ID` identifies a saved session assigned to the supervisor.
- Supply `P4_SUPERVISOR_AUTHORIZATION` or `P4_SUPERVISOR_COOKIE` using the real
  service's authentication. The same pattern applies to `UNASSIGNED`,
  `OTHER_OWNER`, `TRAINEE` and `OWNER` as required by each case. Authorization
  values include the scheme if the service uses one.
- `P4_ALLOW_REVIEW_WRITE=1` and `P4_REVIEW_SESSION_ID` enable writes to a
  separate disposable saved session containing a feedback statement. These
  tests append events and may expose a real authorization defect.
- `P4_OTHER_REVIEW_SESSION_ID` selects a second authorized disposable session
  with a distinct statement ID for the cross-session rejection check.
- `P4_ALLOW_DELETE=1` and `P4_DELETE_SESSION_ID` enable irreversible deletion
  of a separate disposable session owned by `OWNER`.

`UNASSIGNED` and `OTHER_OWNER` must be authenticated identities with no access
to the read target. `TRAINEE` must lack review write permission. Verify the
identities and permissions with P1 before enabling mutation. No credentials or
response bodies are written by the tests. Avoid pytest `--showlocals`.

From the repository root with the backend environment

```text
python -m pytest tests/acceptance/test_p4_live_workflow.py -q
```

Missing configuration produces a blocked skip. When enabled, an absent route or
failed assertion is a failure. Restart the actual service and rerun the read
case after review. Verify linked database, cache and export cleanup with P1.
HTTP responses alone cannot establish persistence or complete deletion.

For HTTP read and validation timings on the confirmed target device, also set
`P4_MEASURE_REPLAY=1` and `P4_TARGET_DEVICE_CONFIRMED=1`, then run with `-s`.
Browser rendering and usability still require the separate device record.

For a persistence check, set `P4_CHECKPOINT_FILE` to a new protected local file
outside the repository and `P4_CHECKPOINT_MODE=record`. Run the test selected
by `-k persistence_checkpoint`. Restart the real service with P1, then set the
mode to `verify` and rerun the same test. The checkpoint stores only hashes and
the revision. Use a stable disposable session with at least one committed review
and no concurrent changes. Record the actual restart and owner evidence separately.
