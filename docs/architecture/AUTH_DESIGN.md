# Authentication and authorisation design

Status: **implemented in the backend for the local prototype.** The frontend still uses its
browser-only demo sign-in and has not been wired to these endpoints. Owner: P1; review with
P4 (review access) and P2 (evaluator access).

## Principles

1. **The server is the boundary.** Every request touching a session, reference, review,
   export or deletion is authorised in the backend. Hiding a route or menu item in the
   frontend is presentation only and never counts as protection.
2. **Identity is server-derived.** Trainee and reviewer IDs come from the authenticated
   session, never from request bodies; forged actor fields are rejected with 422.
3. **Least privilege.** Trainees see their own sessions; supervisors see only the saved
   sessions of assigned trainees; evaluators see no session or reference data. No broad
   supervisor bypass.
4. **No role dropdown as authorisation.**

## Mechanism

- Local accounts in `actors`, passwords hashed with stdlib `hashlib.scrypt` and a random salt.
- `POST /api/v1/auth/login` sets `rehaverse_session`: `HttpOnly`, `SameSite=Strict`,
  `Path=/api`, `Secure` in production. The server stores only a SHA-256 digest of the token
  with an expiry (`REHAVERSE_AUTH_SESSION_MINUTES`, default 120). Logout deletes the row.
- Unsafe methods carrying an `Origin` header are accepted only from the API's own origin or
  `REHAVERSE_CORS_ORIGINS`, in addition to `SameSite=Strict`.
- `CurrentActorDep` in `backend/app/api/deps.py` resolves the actor;
  `backend/app/sessions/access.py` holds the per-resource checks.
- `401` without identity. `404` for a resource that is missing or belongs to someone else,
  with the same body in both cases (D-08). `403` for role-gated actions that disclose nothing.

## Demo accounts

Development only, with a password you choose; none is stored in the repository:

```bash
cd backend
.venv/bin/python -m app.auth.seed
```

This creates `demo@rehaverse.local` (trainee), `supervisor@rehaverse.local` and
`evaluator@rehaverse.local`, and assigns the demo trainee to the demo supervisor. It refuses
to run when `REHAVERSE_ENVIRONMENT=production`.

## Tests

`backend/tests/test_auth_api.py`, `test_references_api.py`, `test_sessions_api.py`,
`test_sessions_analyse.py`, `test_sessions_save_delete.py`.

## Known limits

- No login rate limiting or account lockout. The service is meant to bind to 127.0.0.1.
- No self-service registration or password change; accounts come from the seed command.
- Review write endpoints are P4's and do not exist yet. The trainee write denial is tested
  through `review_context` + P4's planner, not through HTTP.
