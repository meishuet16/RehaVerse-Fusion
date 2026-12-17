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
- The static prototype `login.html` is separate: it still checks hardcoded demo accounts in the page source. They are not real and must not be reused anywhere.

## Notes

- Self-service sign-up is intended to create Trainee accounts only. Supervisor and Evaluator access must be granted by an admin, never chosen on the form.
- The photo in `login.html` is embedded in the file. Source: Sincerely Media on Unsplash (Unsplash licence, free to use).
- The role in `role-nav-prototype.html` is switched with the buttons at the top for preview only. In the real app the server decides the role.
