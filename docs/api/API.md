# API reference (Phase 0)

Base path: `/api/v1`. Interactive docs in development: http://localhost:8000/api/v1/docs
(disabled when `REHAVERSE_ENVIRONMENT=production`).

## Conventions

- Success: `{"data": <payload>, "request_id": "<id>"}`
- Error: `{"error": {"code", "message", "details?"}, "request_id": "<id>"}` — no
  tracebacks, no echoed input values.
- Every response carries `X-Request-ID`. A client may send its own (8–64 chars of
  `[A-Za-z0-9-]`); otherwise the server generates a UUID.
- Status codes follow the contract §4: 400, 401, 403, 404, 409, 413, 422, 500, 503.
- Unimplemented business endpoints are **not registered** and return a structured
  `404 NOT_FOUND` — never fake success.

## Implemented endpoints

| Method | Path | Purpose | Owner |
|---|---|---|---|
| GET | `/health` | Process liveness → `{status: "ok", service, version}` | P1 |
| GET | `/health/ready` | SQLite reachable, foreign keys on, no pending migrations → `{status: "ready", checks}`; otherwise `503 SERVICE_NOT_READY` with `details` | P1 |
| GET | `/exercises` | The two supported exercise categories `{exercise_id, label, summary}` | P1 |

Health endpoints are developer infrastructure; they are never displayed in the UI.
Optional hardware, model weights, datasets and GPUs are not readiness requirements.

## Planned endpoints (contract §4 — not implemented)

`GET /references`, `POST /references`, `POST /references/{id}/approve`,
`POST /sessions`, `POST /sessions/{id}/capture`, `POST /sessions/{id}/analyse`,
`POST /sessions/{id}/save`, `GET /sessions`, `GET /sessions/{id}`,
`GET /sessions/{id}/replay`, `GET|POST /sessions/{id}/reviews`, `DELETE /sessions/{id}`,
`GET /benchmark/runs[/{id}]`, gated `POST /sessions/{id}/watch-import`.
