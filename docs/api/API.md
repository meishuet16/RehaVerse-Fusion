# API reference

Base path: `/api/v1`. Interactive docs in development: http://localhost:8000/api/v1/docs
(disabled when `REHAVERSE_ENVIRONMENT=production`).

## Conventions

- Success: `{"data": <payload>, "request_id": "<id>"}`
- Error: `{"error": {"code", "message", "details?"}, "request_id": "<id>"}` — no
  tracebacks, no echoed input values. Domain rejections put stable codes in
  `details.reason_codes`.
- Every response carries `X-Request-ID`. A client may send its own (8–64 chars of
  `[A-Za-z0-9-]`); otherwise the server generates a UUID.
- Status codes: 400, 401 no identity, 403 role-gated or untrusted origin, 404 missing
  **or not yours** (decision D-08), 409 revision, state or idempotency conflict,
  413 body over 2 MiB, 422 invalid data, 500, 503.
- Authentication is an `HttpOnly` cookie set by `POST /auth/login`. Request bodies never
  carry an actor ID or role; unknown fields are rejected with 422.
- Unimplemented business endpoints are **not registered** and return a structured
  `404 NOT_FOUND` — never fake success.

## Implemented endpoints

Wire models marked *v1* come from `contracts/shared/v1/models.py`.

| Method | Path | Who | Request → `data` |
|---|---|---|---|
| GET | `/health` | anyone | → `{status, service, version}` |
| GET | `/health/ready` | anyone | → `{status, checks}`, or `503 SERVICE_NOT_READY` |
| GET | `/exercises` | anyone | → the two supported exercise categories |
| POST | `/auth/login` | anyone | `{login, password}` → `{pseudonym, role}` + session cookie |
| POST | `/auth/logout` | anyone | → `{logged_out: true}`, revokes the server-side session |
| GET | `/auth/me` | signed in | → `{pseudonym, role}` |
| GET | `/references?exercise_id=` | trainee, supervisor | → latest approved revision summaries (a supervisor also sees their own drafts) |
| POST | `/references` | supervisor | `{exercise_id, name, provenance, sequence, capture_fps?, up_vector?, reference_id?}` → `201` draft summary |
| GET | `/references/{id}/revisions/{revision}` | trainee (approved only), supervisor | → *v1* `ReferenceView` |
| POST | `/references/{id}/revisions/{revision}/approve` | supervisor who created it | → approved summary |
| POST | `/references/{id}/revisions/{revision}/withdraw` | supervisor who created it | → withdrawn summary |
| GET | `/sessions` | trainee: own; supervisor: saved sessions of assigned trainees | → *v1* `SessionView[]` (analysed sessions only) |
| POST | `/sessions` | trainee | *v1* `SessionCreate` → `201` *v1* `SessionCreated` |
| GET | `/sessions/{id}` | owner, or assigned supervisor once saved | → *v1* `SessionView`; `409` before analysis |
| POST | `/sessions/{id}/analyse` | owner | *v1* `AnalysisSubmission` → *v1* `SessionView` |
| GET | `/sessions/{id}/analysis` | owner, or assigned supervisor once saved | → status, reason codes, quality counts, priority, source-labelled statements (no landmarks) |
| POST | `/sessions/{id}/save` | owner | no body → *v1* `SessionView`; `409` unless the analysis is `ANALYSED` |
| GET | `/sessions/{id}/consent` | owner | → `{session_id, consent_version, granted_at, revoked_at, active}`; `404` if none |
| POST | `/sessions/{id}/consent/revoke` | owner | → the same view with `revoked_at` set. Idempotent; final for that session |
| DELETE | `/sessions/{id}` | owner | → *v1* `DeletionReceipt`, only after the transaction committed |
| GET | `/sessions/{id}/replay` | owner, or assigned supervisor once saved | → *v1* `AnalysisView`. **Registered only with `REHAVERSE_FEATURE_SAVED_REPLAY=true`** (off until P4 confirms the browser DTO) |

## Client notes

- **Flow:** `GET /references` → `POST /sessions` → `POST /sessions/{id}/analyse` →
  `GET /sessions/{id}/analysis` → `POST /sessions/{id}/save`. A retake is a new session.
- **Retries:** reuse the same `idempotency_key` with the same body to get the committed
  result back. The same key with a different body is `409`. `save` needs no key.
- **Session status:** `ANALYSED` complete and saveable; `UNASSESSABLE` failed the quality
  gate or input compatibility; `ANALYSIS_INCOMPLETE` passed the gate but a component
  (pause, alignment, priority) is unavailable. Only `ANALYSED` can become `SAVED`.
- **Limits:** 2 MiB body, 1,200 frames, 20 s, 33 landmarks per frame. Send only the required
  landmarks (11, 12, 13, 14, 15, 16, 23, 24): 20 s at 30 fps is about 0.7 MiB with those
  eight and about 2.7 MiB with all 33, which exceeds the body limit.
- **Capture profile:** an attempt must carry the same `pipeline_version`,
  `framing_revision` and `coordinate_version` as its reference. A camera reference needs
  `capture_fps` (30 under the current quality policy), and priority needs `up_vector`.

## Replay and review consent (issue #49)

Saving an attempt is the trainee's consent to replay and supervisor review of that one attempt
(`replay-review-consent-v1`, table `session_consents`). The trainee can withdraw it at any time with
`POST /sessions/{id}/consent/revoke`; saving again never restores it. `GET /sessions/{id}/replay` and
the review routes (both behind `REHAVERSE_FEATURE_SAVED_REPLAY`) answer only while the session is
`SAVED`, the consent is unwithdrawn and the reference revision is `APPROVED`; otherwise replay returns
`503` and review `409`, with no data. A source label such as `APPROVED_RECORDING` is never read as
consent. Sessions saved before migration 0005 have no consent row and stay closed. Consent is deleted
with the session. P4's review service additionally requires both stored sequences to be labelled
`APPROVED_RECORDING`, so a live `CAMERA` attempt still gets `409` on review until P4 and P1 agree how
camera attempts qualify (open point, not changed here).

## Sign-in limit and retention

- **Sign-in limit:** 5 wrong passwords from one address for one login, or 15 from one address
  across all logins, lock further sign-in attempts from that address for 15 minutes
  (`429 TOO_MANY_REQUESTS` with `Retry-After`; a correct password waits too). Another account, or
  the same account from another address, is not affected, and a correct sign-in clears the count.
  The counter lives in memory in the single server process, so a restart clears it.
  Settings: `REHAVERSE_LOGIN_MAX_FAILURES`, `REHAVERSE_LOGIN_LOCKOUT_SECONDS`.
- **Unsaved attempts:** a session that is not `SAVED` is deleted 24 hours after it was created
  (`REHAVERSE_UNSAVED_SESSION_HOURS`). The server checks at startup and every hour
  (`REHAVERSE_RETENTION_SWEEP_MINUTES`). The web client also deletes an unsaved attempt when
  the trainee records again or leaves the Record step.
- **Clean-up command:** `cd backend && python -m app.sessions.cleanup` is a dry run that prints
  counts only. `--apply` deletes unsaved sessions past the limit above, saved sessions older than
  30 days (`REHAVERSE_RETENTION_DAYS`) and audit events older than 180 days
  (`REHAVERSE_AUDIT_RETENTION_DAYS`). Deleting a session cascades to its landmarks, analysis,
  statements, reviews and retry keys, and is audited without any payload.

## Benchmark evidence (P2 router, registered by P1)

`GET /benchmark/runs` and `GET /benchmark/runs/{run_id}` are **EVALUATOR role only**
(401 when signed out, 403 for any other role). They return read-only published aggregates
with `Cache-Control: no-store`. An empty list means no eligible publication; a missing
registry returns 503.

## Not implemented

`GET|POST /sessions/{id}/reviews` (P4; P1 supplies `app.sessions.access.review_context`),
gated `POST /sessions/{id}/watch-import`.
