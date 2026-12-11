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

## P4 Phase 00 — 12 December 2026

| Tool | Purpose | Material generated / transformed | Verification performed | Responsible member |
|---|---|---|---|---|
| ChatGPT / Codex (OpenAI) | P4 branch, baseline and contract readiness audit only | P4 handoff, evidence and contribution log; verified local ignored requirements v0.2 installation; this appended disclosure | Instruction/proposal/requirements/roadmap comparison; 28 package files and 27 manifest hashes checked; Git and base CI verified; existing automated checks and isolated live smoke passed; read-only contract probes recorded; no product functionality changed | Loh Su Ting (P4), task requester; human verification and course-policy confirmation pending |

See [P4 baseline and handoff](replay/P4_BASELINE_AND_HANDOFF.md). Source documents
remain local and ignored. No C0 approval, permitted-use confirmation, signature,
feature acceptance, push, merge or Phase 01 work is implied by this entry.

## P4 independent angle PoC — 12 December 2026

After the user authorised independent work, ChatGPT/Codex (OpenAI) generated the
P4-only internal angle DTW/hold modules, 21 synthetic tests, module documentation
and PoC handoff. Existing fixture inputs, shared contracts and public routes are
unchanged. Verification uses actual automated checks recorded in
`docs/replay/evidence/P4_01_CHECKS.txt`, not clinical or camera validation.
Responsible member: Loh Su Ting (P4); personal verification and course-policy
confirmation remain pending. No shared owner approval, push or merge is implied.

Before submission, each responsible member confirms they reviewed and understand the
listed material, and the team signs the disclosure in each assessed document.
