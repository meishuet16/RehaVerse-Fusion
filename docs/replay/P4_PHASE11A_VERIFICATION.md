# P4 Phase 11A verification

## Scope and status

Phase 11A prepares contract regression and acceptance infrastructure. P4 remains
**INTEGRATION_PENDING**. This is not final A1–A8 acceptance or release approval.
The work started on `feat/p4-production-integration` at `ae4cf72`.
The contract and integration preparation commits are `1996b89` and `2f91c6a`.

The [coverage audit](P4_PHASE11A_COVERAGE.md) maps all P4-F01–F12 and
P4-T01–T11. The [acceptance plan](P4_PHASE11A_ACCEPTANCE_PLAN.md) includes
ten A1 runs, A2/A7 fault cases, A4 annotation and evaluation, and target-device
usability and performance records. No participant recordings were collected.

## Executed checks

Commands below ran locally on Windows 11, Python 3.13.14. Tests were run on the
working tree containing the Phase 11A changes. The target laptop was not confirmed.

From the repository root with the backend Python environment

```text
python scripts/export_shared_contract.py --check
python scripts/export_contract_schemas.py --check
python scripts/generate_synthetic_fixtures.py --check
python tests/contracts/generate_p4_producer_cases.py --check
python -m pytest tests -q
ruff check tests/acceptance tests/contracts/generate_p4_producer_cases.py
ruff format --check tests/acceptance
```

All generation checks passed. Root tests produced **34 passed, 12 skipped**.
Ten live acceptance cases were skipped because production acceptance was not
enabled. Two existing opt-in live smoke tests were also skipped. The five
annotation evaluator checks use synthetic Appendix B input. Ruff passed.

From `backend`

```text
python -m pytest -q
python -m app.replay.dtw_experiment --repeats 5
python -m app.replay.pause_experiment
```

Backend **386 passed**. Appendix B retained 61 reference and 106 attempt samples,
raw DTW cost 0, reference hold 0 ms and attempt hold 1500 ms. The synthetic
annotation error was 0 ms. The local DTW median was 9.4023 ms over five runs.
This is a CPU algorithm measurement and does not establish target-laptop or
camera latency. Raw results are [DTW](evidence/P4_PHASE11A_DTW.json) and
[pause](evidence/P4_PHASE11A_PAUSE.json). Earlier experiments are preserved.

From `frontend`

```text
npm run typecheck
npm run lint
node tools/generate-replay-validator.mjs --check
npm run test -- --maxWorkers=2
npm run build
npm run format:check
```

Typecheck, lint, validator freshness, build and **257 tests across 30 files**
passed. The generated synthetic producer cases exercise both exercise IDs
through the actual P3/P4 calculation and the frontend validator and adapter.
The fixture has no approved display projection, so replay remains unavailable.
This does not establish camera or production acceptance.

The full Prettier check **failed** on 59 existing files outside the changed P4
files. The new frontend test passed its targeted Prettier check. Generated JSON
is excluded from formatting and checked against its generator. See the
[format transcript](evidence/P4_PHASE11A_FORMAT_CHECK.txt). Shared and teammate
files were left unchanged.

The first producer export failed because the repository root was absent from
the script import path. The path was corrected and the freshness check passed.
Ruff initially reported one long line in the new generator. Formatting and
the subsequent Ruff check passed.

## Live gates

The app OpenAPI currently exposes `/api/v1/exercises`, `/api/v1/health` and
`/api/v1/health/ready`. Session, replay and review routes are not registered.
P1 must provide real server identity, assignment checks, session storage,
transactional review and linked deletion. P1/P3 must supply the approved display
projection. The opt-in tests in `tests/acceptance` require disposable authorized
test sessions and real credentials. A restart checkpoint compares protected
local hashes before and after an actual restart. Linked DB/cache/export cleanup
requires P1 inspection. None of these live checks was executed here.

A1 is 0/10 executed. A2 integrated faults, independent real A4 annotation,
A7 access and deletion, and target-device usability and timing remain blocked.
A3/A5 evidence and A6/A8 gate decisions remain with their owners. No full
acceptance, clinical validation, release tag or deployment is claimed.
