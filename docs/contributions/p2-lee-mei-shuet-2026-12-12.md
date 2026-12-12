# Contribution log — Lee Mei Shuet (P2, data and model evaluation)

**Period:** 12 Dec 2026 (Phases 00–07 on `feat/p2-ml-research`, base `main` at `411c608`)
**Tracking issue:** #1 "P2: offline ML benchmark (KIMORE cTS regression; UI-PRMD m07 fallback)"
**Delivery:** one final PR to `main` (see the PR linked from issue #1). Not merged.

## Work completed

| Phase | Item | Type | Commits |
|---|---|---|---|
| 00 | Isolated ML environment, data-access record, local data workspace | code / doc | `283f43e`, `5058ad2`, `f1b05e8` |
| 01 | Recording interfaces, KIMORE / UI-PRMD adapters, validation and exclusion reasons, inventory CLI, frozen subject-grouped folds | code / test | `83742a0`, `b66ea91`, `16561c8`, `7407512`, `5ea0452` |
| 02 | Deterministic transforms, movement features, training-fold baselines, leakage-safe feature models, reproducible baseline runner | code / test | `45ed751`, `1b0c3a5`, `844db3e`, `3c90c6a`, `70415b3` |
| 03 | Scratch 1D CNN, sequence loaders, early stopping, checkpoint recovery, CNN CLI, execution evidence (synthetic) | code / test | `83b11c1`, `016c441`, `4367963`, `00fe0ff`, `79d4baa` |
| 04 | Matched prediction checks, MAE with subject-cluster bootstrap, Macro-F1 and class recall, error analysis, fail-closed publication, report | code / test / doc | `f61bd0b`, `4f915a2`, `483a4e6`, `6bf32b3`, `4c410f3` |
| 05 | Read-only benchmark API: bounded evidence repository, contract mapping, endpoints, security tests, P1 handoff | code / test / doc | `69d3c5a`, `9148004`, `f33e97c`, `b4f53a0` |
| 06 | Research Lab UI at `/research`: validated data states, study layout, comparison chart, experiment explorer, error analysis and limitations, responsive and accessibility pass | code / test | `916b197`, `315ce68`, `4fa17df`, `6781c2a`, `2d8aa74`, `b62907f` |
| 07 | Final verification, reproduction guide, report text, this log, handoff | doc | Phase 07 commits on the same branch |

## Traceability (O3 / A5)

The O3 and A5 labels follow the submitted proposal. **P2 must confirm the mapping against the
proposal before citing it**, because the proposal was not readable during implementation.

| Requirement | Implementation | Evidence | Status | Blocker |
|---|---|---|---|---|
| O3: offline learned-model benchmark, KIMORE cTS regression (primary) | `ml/datasets/kimore.py`, `ml/training/`, `ml/models/` | ML tests (synthetic), report §3 | Implemented, not run on real data | KIMORE host unreachable; file layout unverified; no permission |
| O3: UI-PRMD m07 fallback | `ml/datasets/uiprmd.py` (format from the paper) | ML tests (synthetic) | Implemented, not run on real data | Official page unavailable; licence unverified |
| O3: subject-independent evaluation | `ml/common/splits.py`, frozen split IDs `kimore_ex1_subject5fold_v1`, `uiprmd_m07_subject5fold_v1` | `test_splits.py`, leakage tests | Implemented and verified | Real folds need real data |
| O3: baselines and feature models | `ml/models/baselines.py`, `feature_models.py` | `test_baselines.py`, `test_feature_models.py`, `test_run_baselines.py` | Implemented and verified (synthetic) | Real data |
| O3: scratch 1D CNN | `ml/models/cnn.py`, `ml/training/cnn_trainer.py`, `run_cnn.py` | `test_cnn.py` (full PyTorch env) | Implemented and verified (synthetic) | Real data |
| A5: held-out metrics with uncertainty | `ml/evaluation/` | `test_eval_*.py` | Implemented and verified | No real predictions |
| A5: permitted aggregate publication | `ml/evaluation/publish.py`, `docs/experiments/p2/permissions.json`, `published_runs.json` | `test_eval_publish.py`; validator refuses synthetic (exit 7) and unpermitted (exit 5) runs | Implemented and verified | Nothing eligible to publish |
| A5: benchmark API | `backend/app/benchmark/` | 87 backend tests incl. `test_benchmark_*` (isolated app) | Implemented, **awaiting P1 registration** | `backend/app/api/router.py` is P1-owned |
| A5: Research Lab | `frontend/src/features/benchmark/` | 59 frontend tests; browser checks at 1440 / 1024 / 390 / 320 px with test fixtures | Implemented, awaiting registration and real runs | As above |
| Data provenance and permission | `docs/experiments/p2/DATA_ACCESS_AND_PROVENANCE.md` | Rechecked 12 Dec 2026 | Recorded | Permission pending for both datasets |

## Reviews given

None in this period.

## Decisions and design input

- The two tasks are never merged, and neither is connected to webcam users
  (`Analysis.learned_result` stays null).
- Publication is fail-closed: a run appears only if it is complete, not synthetic, permitted
  and allowlisted in a reviewed commit.
- The Research Lab compares only runs with the same dataset version and split, and never picks
  the best of several reruns.
- Error analysis shows only fields the contract carries. Fold, residual and confusion summaries
  need a contract extension (proposed in `backend/app/benchmark/README.md`).

## Tests and evidence produced

Final pass on 12 Dec 2026: see [`docs/testing/P2_VERIFICATION.md`](../testing/P2_VERIFICATION.md).
No real benchmark results exist. Synthetic smoke runs are software checks only and are not
reported as findings.

## Blockers and help needed

1. **Data access (blocking real results):** KIMORE's official page times out, and UI-PRMD's
   page now returns HTTP 403 on the university 404 page. A team decision is needed on contacting
   the dataset authors or the lecturer.
2. **P1: register the benchmark router** in `backend/app/api/router.py` (two lines; see
   `backend/app/benchmark/README.md`).
3. **Proposal mapping:** confirm the O3/A5 rows above against the submitted proposal.

## Handoff notes

- **P1:** apply the router patch. No other shared file needs to change, and the `BenchmarkRun`
  contract is unchanged.
- **P3:** the UI-PRMD m07 fuzzy-rule comparison (`UIPRMD_M07_RULE_COMPARISON`) is independent.
  P2 code does not import or modify it, and the P2 fallback task is separate.
- **Optional or stretch, not attempted:** frozen MOMENT encoder, any smartwatch data and any
  human pilot. A pilot needs an approved protocol and consent first.

## AI use (P2 work)

| Tool | Purpose | Material generated or transformed | Verification performed | Responsible member |
|---|---|---|---|---|
| Claude Code (Anthropic, Claude Opus model) | Implementation assistant for Phases 00–07 under a written P2 execution contract | Most code, tests and documentation in the P2 commits above (`ml/`, `backend/app/benchmark/`, `frontend/src/features/benchmark/`, `docs/experiments/p2/`, this log) | Automated test suites, lint, type checks, build, evidence validator, and browser checks with fixtures (counts in `docs/testing/P2_VERIFICATION.md`). **Human review by the responsible member is pending.** | Lee Mei Shuet (P2), to confirm after review |

The shared [`docs/ai-use.md`](../ai-use.md) record is not edited here. Its owner should add a
P2 row with the same content once the responsible member has reviewed the material. No AI
co-author trailers, badges or repository access were added.
