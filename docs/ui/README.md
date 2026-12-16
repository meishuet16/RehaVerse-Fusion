# UI design prototypes

Standalone HTML files used to agree the look of RehaVerse before it is built into the React app (`frontend/`). Open them directly in a browser; no server or build step is needed. They are design references, not part of the production bundle.

| File | What it shows |
|---|---|
| `login.html` | Sign in and Create account page (photo panel, typing headline). |
| `role-nav-prototype.html` | Navigation bar per role (Trainee, Supervisor, Evaluator) and the avatar account menu. |

## Demo account (temporary, for the demo only)

`login.html` has **no backend**. The sign-in is hardcoded to one demo account so the flow can be shown:

| Field | Value |
|---|---|
| Email | `demo@rehaverse.local` |
| Password | `demo1234` |

- Any other email or password shows "Email or password is incorrect."
- Create account only validates the form, then returns to Sign in. It does **not** store anything.
- The credentials are in plain text in the page source (`DEMO_ACCOUNT` in `login.html`). They are not real and must not be reused anywhere.
- This is a stand-in until the backend auth API exists. Real accounts, hashed passwords, sessions and roles are P1 auth work (see `docs/architecture/AUTH_DESIGN.md`). Remove `DEMO_ACCOUNT` when that is wired in.

## Notes

- Self-service sign-up is intended to create Trainee accounts only. Supervisor and Evaluator access must be granted by an admin, never chosen on the form.
- The photo in `login.html` is embedded in the file. Source: Sincerely Media on Unsplash (Unsplash licence, free to use).
- The role in `role-nav-prototype.html` is switched with the buttons at the top for preview only. In the real app the server decides the role.
