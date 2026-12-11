# Authentication and authorisation design (proposal)

Status: **design only — no authentication exists yet.** Owner: P1; review with P4
(review access) and P2 (evaluator access).

## Principles

1. **The server is the boundary.** Every request touching a session, reference, review,
   export or deletion is authorised in the backend. Hiding a route or menu item in the
   frontend is presentation only and never counts as protection.
2. **Identity is server-derived.** `trainee_id` and `reviewer_id` come from the
   authenticated session, never from request bodies; forged actor IDs are rejected.
3. **Least privilege.** Trainees see their own sessions; supervisors see only assigned
   trainees; evaluators see only permitted aggregate benchmark results. No broad
   supervisor bypass.
4. **No role dropdown as authorisation.**

## Proposed mechanism (local prototype)

- Local accounts (`actors` table) provisioned by a team script; passwords hashed with a
  modern KDF (e.g. Argon2id or scrypt via stdlib `hashlib.scrypt`).
- Session cookie: `HttpOnly`, `SameSite=Strict`, short expiry; server-side session
  record. Local HTTP only during development.
- FastAPI dependency `CurrentActorDep` (placeholder noted in `backend/app/api/deps.py`)
  resolves the actor; per-resource checks in each feature service.
- `401` without identity, `403` (or consistent `404` concealment — P1 to choose) when
  denied. Denials are audit events without personal payloads.

## Frontend behaviour now (Phase 0)

- `WorkspaceGate` renders a "Supervisor sign-in required" state for `/supervisor` and
  never mounts protected panels, so no protected records are requested.
- Research Lab shows only public descriptions of planned experiments; no results exist.
- Trainee pages show empty or unavailable states; no session API is called.

## Tests required before any protected endpoint ships

- Unauthenticated → 401; trainee reading another trainee's session → denied.
- Unassigned supervisor reviewing → denied; trainee posting a review → denied.
- Forged `reviewer_id` / `trainee_id` in body ignored or rejected.
- Deletion by non-owner denied; deletion clears linked records.
