# UI design prototypes

Standalone HTML files used to agree the look of RehaVerse before it is built into the React app (`frontend/`). Open them directly in a browser; no server or build step is needed. They are design references, not part of the production bundle.

| File | What it shows |
|---|---|
| `login.html` | Sign in and Create account page (photo panel, typing headline). |
| `role-nav-prototype.html` | Navigation bar per role (Trainee, Supervisor, Evaluator) and the avatar account menu. |

## Sign-in

The login page runs in the real app (`npm run dev` in `frontend/`, then open http://localhost:5173) and lives in `frontend/src/features/auth/`. It signs in through the backend: `POST /api/v1/auth/login` sets an HttpOnly session cookie, `GET /api/v1/auth/me` restores the session on page load, and `POST /api/v1/auth/logout` ends it. Nothing about the session is stored in the browser. The backend must be running (`bash scripts/dev-backend.sh`) and seeded with the demo accounts (`cd backend && .venv/bin/python -m app.auth.seed`, which asks you to choose a password; see `docs/architecture/AUTH_DESIGN.md`).

| Role | Email | Sidebar menu | Lands on |
|---|---|---|---|
| Trainee | `demo@rehaverse.local` | Capture, My Sessions | Capture (`/exercises`) |
| Supervisor | `supervisor@rehaverse.local` | Review Queue, Sessions, References | Review Queue (`/supervisor?tab=reviews`) |
| Evaluator | `evaluator@rehaverse.local` | Benchmark | Benchmark (`/research`) |

Settings and Sign out are in the avatar menu for every role. The menu only controls what is shown; real access control is enforced by the backend.

- A wrong email or password shows "Email or password is incorrect." If the backend is not reachable the page says so instead.
- The API returns only a pseudonym and a role, so the avatar menu shows the pseudonym; the email is shown only in the tab that signed in.
- Create account only validates the form, then returns to Sign in. The backend has no self-service sign-up, so it does **not** store anything.
- Sign-out is shown at once, then sent to the server. If the server call fails the HttpOnly session may still be valid, so the login page warns and offers "Retry sign-out". Sign-in, sign-out and retry run one at a time, and a successful sign-in clears an old warning.
- Capture loads the references for the chosen exercise from `GET /references?exercise_id=...` each time the Reference step opens (approved revisions only). The choice is kept as reference id and revision; a choice that is no longer approved is cleared. It shows loading, error with retry, and empty states.

### What has and has not been checked

- **Automated, mocked network** (`npm run test` in `frontend/`): sign-in, sign-out, session restore, the references step and the session client run against a faked `fetch`, not the real backend.
- **Not yet done:** a run of the real backend and the frontend together in a browser (seed accounts, approve a reference as a supervisor, sign in as a trainee, reach the Camera step). Record that run here with the date and commit when it is done; until then do not treat the mocked tests as evidence of combined integration.

- The static prototype `login.html` is separate: it still checks hardcoded demo accounts in the page source. They are not real and must not be reused anywhere.

## Notes

- Self-service sign-up is intended to create Trainee accounts only. Supervisor and Evaluator access must be granted by an admin, never chosen on the form.
- The photo in `login.html` is embedded in the file. Source: Sincerely Media on Unsplash (Unsplash licence, free to use).
- The role in `role-nav-prototype.html` is switched with the buttons at the top for preview only. In the real app the server decides the role.
