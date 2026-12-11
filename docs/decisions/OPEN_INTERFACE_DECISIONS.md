# Open interface decisions

To be resolved at the interface freeze (checkpoint C0) and before the Design
submission on **21 December 2026**. Proposed resolutions are suggestions only —
**none is approved**. Record approver names and dates when decided.

Status values: `OPEN` · `PROPOSED` · `APPROVED` · `REJECTED` · `SUPERSEDED`.

| ID | Decision | Affected owners | Status |
|---|---|---|---|
| D-01 | Pause measurement interface inputs | P3, P4 | OPEN |
| D-02 | Feature and pause JSON consistency | P1, P3, P4 | OPEN |
| D-03 | Missing-frame representation | P1, P3, P4 | OPEN |
| D-04 | Trunk-lean semantics | P1, P3, P4 | OPEN |
| D-05 | Shared synthetic landmark fixtures | All | OPEN |
| D-06 | Frontend route names | P1 (+ page owners) | PROPOSED |
| D-07 | Contract freeze and schema single source of truth | All | PROPOSED |
| D-08 | Authentication mechanism and 403 vs 404 concealment | P1, P4 | OPEN |

---

### D-01 — Pause measurement interface

**Issue.** Contract §3 proposes `measure_pause(sequence, mask, pause_config)`, but P4's
algorithm defines the *interior active interval* using reference-relative motion
onset/end — it needs reference excursion or reference features that the signature
does not supply.
**Proposed resolution.** `measure_pause(attempt, attempt_mask, reference_summary, pause_config)`
where `reference_summary` carries reference excursion and onset/end thresholds
computed once by P3's feature extractor (no duplicate feature code in P4).
**Rationale.** Keeps pause in original time (P4) while avoiding a second
implementation of spatial features.

### D-02 — Feature and pause JSON consistency

**Issue.** The Phase 0 brief asks to align analysis examples with
`03_IMPLEMENTATION_DEFAULTS.md`, which was **not in the received package (v0.1)**.
Needed fields: left- and right-side excursion, reference and attempt excursion,
dominant range deficit, detected pause intervals.
**Proposed resolution.** Extend `FeatureResult` with `left_excursion_deg`,
`right_excursion_deg`, `reference_excursion_deg`, `attempt_excursion_deg`,
`dominant_side`, and `PauseResult` with `intervals: [{start_ms, end_ms, duration_ms}]`
plus the longest. Confirm against v0.2 defaults before changing the draft models.

### D-03 — Missing-frame representation

**Issue.** Expected sampling slots vs received frames vs missing frames, quality masks,
original frame indices, DTW path indices and replay mapping must agree.
**Proposed resolution.** (1) Keep every received frame (`detected=false` with empty
landmarks for detection failures). (2) Represent capture drops as explicit gaps derived
from `t_ms` deltas > 1.5 × median interval, recorded in `QualityResult.diagnostics`,
never as fabricated frames. (3) `valid_mask` is indexed by `frame_index`. (4) DTW paths
store **original** `frame_index` values, so replay maps directly to real samples.
(5) Usable ratio denominator = received frames + detected gap slots (P1/P3 to confirm).

### D-04 — Trunk-lean semantics

**Issue.** "Trunk lean" can mean absolute lean relative to vertical (as in the UI-PRMD
m07 rule-study protocol) or the difference from the reference's lean (webcam workflow).
**Proposed resolution.** Two explicit fields: `trunk_lean_abs_deg` (vs vertical) and
`trunk_lean_rel_deg` (attempt − reference). Fuzzy rules in the webcam workflow use the
relative value; the m07 study keeps the absolute value as its protocol specifies.
User text always says "compared with your reference".

### D-05 — Shared synthetic landmark fixtures

**Issue.** Modules need common deterministic `PoseSequence` inputs with geometry that
yields known angles (not only angle arrays).
**Proposed resolution.** P3 publishes the joint map and a generator producing
landmark sequences from target angles; P4 adds paused and missing-frame variants. Set:
reference, reference-like, paused (1.5 s), reduced range, trunk lean, missing frames,
occluded (45/61), exact 80 % boundary, unsupported exercise. See `fixtures/README.md`.

### D-06 — Frontend route names

The contract suggests `/capture`, `/sessions/:id`, `/review`, `/benchmark`; the Phase 0
brief specifies user-oriented routes. **Implemented (proposed):** `/`, `/exercises`,
`/motion-mirror`, `/sessions`, `/supervisor`, `/research`, `/settings`, with
`/sessions/:id` reserved for session detail. Paths are defined once in
`frontend/src/app/routes/navigation.ts`.

### D-07 — Contract freeze and single source of truth

**Implemented (proposed):** Pydantic models in `backend/app/contracts/models.py` are the
source; `scripts/export_contract_schemas.py` writes `contracts/jsonschema/v1/`; the
TypeScript view is hand-maintained and checked against the schema by
`frontend/tests/contracts.test.ts`. CI fails on schema drift. The contract remains
`x-status: DRAFT` until all four owners approve.

### D-08 — Authentication and concealment

See `docs/architecture/AUTH_DESIGN.md`. Choose session mechanism, password hashing and
whether denied resources return 403 or a consistent 404.

---

## Other unapproved technical defaults introduced in Phase 0

| Default | Where | Why | Needs |
|---|---|---|---|
| TypeScript pinned to 6.0 (not 7.0) | `frontend/package.json` | `typescript-eslint` 8.75 supports < 6.1 | Revisit when supported |
| Raw `sqlite3` + SQL migrations (no ORM) | `backend/app/db` | Small, transparent, no extra dependency | P1 approval |
| WAL journal mode | `Database.connect` | Safe concurrent reads | P1 approval |
| Vite proxy `/api` → `:8000` | `vite.config.ts` | Same-origin in development | — |
| Auto-migrate at startup in development | `REHAVERSE_AUTO_MIGRATE` | Convenience | Disable for release rehearsal? |
| Fonts bundled locally (Inter, Manrope) | `@fontsource-variable/*` | No external requests | — |
| `lucide-react` icons | frontend | Consistent, tree-shaken icon set | — |
