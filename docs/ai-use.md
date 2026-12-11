# Generative AI use record

Required by the lecturer's instruction (§8): name the tool, purpose, material generated
or transformed, verification performed and the responsible team member. Use is subject
to the lecturer's course policy. Students remain accountable for every submitted
element and must be able to explain it.

| Date | Tool | Purpose | Material generated / transformed | Verification performed | Responsible member |
|---|---|---|---|---|---|
| 24 Nov 2026 (proposal) | ChatGPT (OpenAI) | Proposal revision and reproducibility checks | Draft edits, synthetic Python check, public-data ingestion check | Primary sources checked; Python checks executed (per proposal App. C) | Wong Jia Hui |
| 12 Dec 2026 | Requirements package v0.1 (AI-assisted, per its README) | Translate proposal into engineering requirements | `_requirements/*.md` (local only) | To be verified by each member against I and P | Each member for own file |
| 12 Dec 2026 | Claude Code (Anthropic) | Phase 0 repository foundation | Frontend shell and design system, FastAPI backend, SQLite infrastructure, draft contract models, tests, CI, scripts, docs | Automated: lint, type check, 21 frontend tests, 34 backend tests, 9 cross-module tests, 9 ML tests, production build, live HTTP smoke tests (see `docs/testing/PHASE_0_VERIFICATION.md`). **Human review pending.** | _To be confirmed by the team member who requested it_ |

Before submission, each responsible member confirms they reviewed and understand the
listed material, and the team signs the disclosure in each assessed document.
