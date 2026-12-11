# Module ownership

Follows the submitted proposal, Appendix A. Ownership means *primary author and
reviewer*, not exclusive knowledge — all four members must understand the whole system.
Changes to another owner's module require that owner's review.

| Directory | Primary owner | Notes |
|---|---|---|
| `frontend/src/app/` | P1 Wong Jia Hui | Shell, routing, navigation, providers, workspace gate |
| `frontend/src/features/overview/` | P1 | |
| `frontend/src/features/capture/` | P1 | Reference selection, guided capture, reference approval panel |
| `frontend/src/features/sessions/` | P1 | |
| `frontend/src/features/perception/` | P3 Christ Ting Shin Ling | Framing, MediaPipe, tracking quality, fault messages |
| `frontend/src/features/replay/` | P4 Loh Su Ting | MotionMirror |
| `frontend/src/features/review/` | P4 | Supervisor Workspace page and review panel |
| `frontend/src/features/benchmark/` | P2 Lee Mei Shuet | Research Lab |
| `frontend/src/features/settings/` | P1 + P3 | P3 owns camera and wearable sections |
| `frontend/src/shared/` | P1 coordinates | Changes reviewed by affected consumers |
| `backend/app/core/`, `api/`, `db/` | P1 | |
| `backend/app/sessions/`, `references/` | P1 | |
| `backend/app/perception/` | P3 | Quality Gate thresholds calibrated by P1 |
| `backend/app/replay/` | P4 | DTW, original-time pause |
| `backend/app/review/` | P4 | Persistence/access integration with P1 |
| `backend/app/benchmark/` | P2 | |
| `backend/app/contracts/`, `contracts/` | P1 coordinates all | Every producer and consumer approves changes |
| `backend/migrations/` | P1 | Schema coordinated with P3 (pose/analysis) and P4 (review) |
| `ml/` | P2 | P3 owns fuzzy-rule evaluation logic for the m07 rule study |
| `wearable/` | P3 | Gated |
| `fixtures/` | All | P3 + P4 build landmark fixtures; P1 reviews |
| `tests/contracts/`, `tests/integration/` | All | P1 coordinates CI |
| `tests/acceptance/` | All | P4 coordinates |
| `docs/` | All | P2 integrates the report |
| `.github/`, `scripts/` | P1 | |

## Cross-module handoffs (from the requirements)

- **P3 → P4:** joint mapping, valid masks, angle definitions → used by `measure_pause` / `align_dtw`.
- **P4 → P1/P3:** `measure_pause` (original time) and `align_dtw` with fixtures and config versions.
- **P1 → P4:** authorised session, persistence, server-derived reviewer identity.
- **P2 → all:** verified aggregate benchmark results and limitations for the Research Lab and report.

## Frontend route ownership

| Route | Page | Owner |
|---|---|---|
| `/` | Overview | P1 |
| `/exercises` | Exercises | P1 + P3 |
| `/motion-mirror` | MotionMirror | P4 |
| `/sessions` | My Sessions | P1 |
| `/supervisor` | Supervisor Workspace | P1 + P4 |
| `/research` | Research Lab | P2 |
| `/settings` | Settings | P1 + P3 |
