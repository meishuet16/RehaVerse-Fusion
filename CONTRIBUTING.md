# Contributing to RehaVerse Fusion

Rules from the team charter (proposal Appendix A) and the lecturer's instruction.

## Workflow

1. **Open or pick a GitHub Issue** (templates: task, bug, interface decision). Link
   requirement IDs.
2. **Branch from `main`** with an issue-linked name, e.g. `feat/12-quality-gate`,
   `fix/31-replay-seek`, `docs/40-design-report`.
3. **Keep changes inside your module** (see `docs/architecture/MODULE_OWNERSHIP.md`).
   Changes to shared contracts, routing, migrations or shared components need the
   affected owners' review.
4. **Run the checks** — `./scripts/test-all.ps1` or `./scripts/test-all.sh`.
5. **Open a pull request** using the template. At least **one teammate approval** is
   required before merging. `main` must stay runnable.
6. **Log your contribution weekly** in `docs/contributions/` (template provided).

Never force-push shared branches, rewrite shared history, or merge unreviewed work.

## Module boundaries

- Frontend features import each other only through their `index.ts`
  (enforced by ESLint `no-restricted-imports`).
- Shared UI comes from `frontend/src/shared/components` — do not restyle locally;
  extend the design system instead (`docs/architecture/DESIGN_SYSTEM.md`).
- Backend routers live in their feature package; P1 registers them in
  `backend/app/api/router.py`.
- Do not duplicate algorithms across modules (e.g. pause measurement lives only in
  `backend/app/replay`).

## Shared contract changes

1. Propose with the *Interface / contract decision* issue template.
2. Update `backend/app/contracts/models.py`.
3. `python scripts/export_contract_schemas.py` and update
   `frontend/src/shared/types/contracts.ts`.
4. Record the decision in `docs/decisions/OPEN_INTERFACE_DECISIONS.md`.
5. All affected owners approve the PR.

## Database changes

Add a new numbered file in `backend/migrations/` (`NNNN_description.sql`). Never edit
an applied migration. P1 reviews all migrations.

## Data, privacy and integrity

- No secrets, `.env`, databases, raw video, personal recordings, participant data,
  restricted datasets or model weights in Git.
- Use labelled synthetic fixtures for development. No human data collection without
  the lecturer-approved protocol and adult consent.
- Never fabricate metrics, results, screenshots or evidence. Report failures.
- No clinical claims in UI, code comments, docs or commit messages.

## Generative AI

Allowed only within the course policy. Disclose every use in `docs/ai-use.md` and the
PR (tool, purpose, material, verification, responsible member). You must be able to
explain every line you submit.
