# P2 completion record · 19 December 2026

Lee Mei Shuet · SCSE3103 · RehaVerse Fusion · [Issue #1](https://github.com/meishuet16/RehaVerse-Fusion/issues/1)

**Decision.** Offline A5 and the evaluator software are implemented for the
approved binary fallback. Real aggregates remain private. This record verifies
engineering and experimental coverage. It does not establish clinical validity,
webcam transfer, model superiority or completion of the group submission.

## Reviewed history

| Work | Pull requests and commits | Review |
| --- | --- | --- |
| Source and reconstruction | #13 ecf57e50, #14 5727687e, #15 14425ae9, #43 74d31032 | Sheng554 (#13, #14), Christting (#15, #43) |
| Experiment and evaluation | #44 3dd35bfa, #46 817a4cdc | Sheng554 |
| Central access | #48 9e95e51 merged as 1062f02 into #47 | meishuet16 reviewed P1's change |
| API review | #47 merged b4313b7 after 1f3b3e3 synchronized main. 43716bf covered caps and intervals, df15f16 typed the publisher, 93ca1a3 tested both routes | jiahui-1101 |
| Research Lab | #50 merged 6eca2ab1cb8f5ea1bdd23093ad683f9b1fbd4e4e. e59387b access and evidence states, 4f56081 comparisons and errors, 9283ffd browser checks, bb5f3bc verification | Sheng554 on bb5f3bc |
| Evidence reconciliation | [#42 commits](https://github.com/meishuet16/RehaVerse-Fusion/pull/42/commits) preserve b8cbe3e, 20c0d9c and b8157e0. The later reconciliation retains B2 history and supersedes its handoff. | [Review and merge record](https://github.com/meishuet16/RehaVerse-Fusion/pull/42) |

Reconciliation abaa7da and design update 6f7bf0e are included in #42. Resolve the final merge ID, reviewed head and current
main directly from GitHub after merge. Compare the following with local HEAD.

```sh
gh pr view 42 --json state,mergeCommit,headRefOid,reviews,statusCheckRollup
git fetch origin main
git rev-parse HEAD origin/main
git status --short
```

## Evidence and scope

[Chronology](P2_BENCHMARK_REPORT.md) distinguishes inventory from eligibility.
KIMORE has exercise-level cTS without recording keys. No trial received a
fabricated score. [Phase C](PHASE_C.md) records raw UI-PRMD Kinect m07 channels,
nominal timing, training-only scaling and participant-held-out selection.
Each of five folds held out two of ten people and 40 episodes. Majority,
logistic regression and a randomly initialized 1D CNN completed 15 fits across
the three methods. Each has 200 unique out-of-fold decisions, no failed folds
and no episode exclusions. [Phase D](ERROR_ANALYSIS.md) evaluated pooled
Macro-F1, accuracy, per-class precision and recall, confusion counts, errors and
three paired contrasts. It used 2,000 participant-cluster resamples with seed
3103. The intervals condition on fixed predictions and only ten participants.

| SHA-256 | Value |
| --- | --- |
| Phase C dataset | `b500a65a851868b563213f93670c43ae5b5adba45b89ef9fd2983a12eb34fcae` |
| Participant split | `9bb98d5ad0c2588db81088e5a8e7d34fd0c62cb614d2d540532448012c556c46` |

Both values match the [readiness snapshot](phase_c_readiness.json). The local
Phase C verification file and Phase D evaluation and rendered report matched their
three recorded SHA-256 values on read-only recheck. No retraining or rewriting.
P3 #45 includes geometry and reference selection software. [Handoff](HANDOFF.md)
and #35 cover the remaining A3 decisions. Author rotations, vertical and physical
scale need explicit interpretation before a geometry-dependent comparison.

## Verification

- Local Phase E work included 585 backend tests on the earlier Phase E branch, 190 full ML
  tests, and 34 root tests with 12 skipped. Ruff, contract and fixture checks passed.
  The current API, integration and security subset passed 31 tests using an isolated
  pytest temporary directory. The final ML and root reruns repeated the counts
  above. The local checkout had Ajv 6.15.0. The replay validator matched when
  checked from an isolated LF export with the locked Ajv 8.20.0. Counts overlap
  and should not be summed.
- Local frontend lint, type checking, LF Prettier, production build and 337 tests
  passed during Phase F. A concurrent rerun passed 336/337 after the Capture
  heading timed out. All 16 login tests passed in isolation, followed by a
  clean rerun of all 337 tests in 36 files without test changes.
  The build warns about large chunks. Simulated canvas warnings are not camera evidence.
- [#50 CI](https://github.com/meishuet16/RehaVerse-Fusion/actions/runs/50344845469)
  passed all three jobs. Backend 596 passed, root 34 passed and 12 skipped,
  frontend 337 passed, lightweight ML 166 passed and 5 skipped.
- Three Chrome scenarios were exercised independently and again in sequence.
  [Research Lab](PHASE_F.md) covered the empty registry and three isolated,
  clearly marked synthetic runs at 390, 820 and 1440 pixels. No page overflow
  or overlapping recall intervals remained. The experiment list scrolls inside
  a focusable region. Detail requests and dialog opening worked at all widths.
  Keyboard and accessible table tests are limited to tested paths. No assistive
  technology certification or device-wide compatibility is claimed.
- Navigation required the test backend, demo accounts and an approved synthetic
  reference. The stock P4 live replay script timed out because it attempts a
  second login with demo credentials after seeding different accounts. An in-memory
  run used the seeded trainee and supervisor directly through the login form and
  matched the trainee menu name. The original replay assertions passed, including
  SQLite queue and reload with projection withheld. The tracked P4 script remains
  unchanged and needs owner maintenance.

For the navigation rerun, use a fresh test SQLite file with
`tests.p1_support.World(settings).reference()` and demo accounts from the test
seed helper. Point `VITE_BACKEND_URL` at that loopback instance and run
`node tests/browser/verify-navigation.mjs` from frontend. For live replay
the local compatibility run of `verify-live-integration.mjs` omitted both
pre-login calls, used the server fixture identities in the form and matched
the seeded trainee pseudonym. No assertions about saved sessions, review
or reload changed. Run those two checks sequentially before the Research Lab
script to reproduce the combined sequence.

### Research Lab screenshots

| Registry | Desktop | Tablet | Mobile |
| --- | --- | --- | --- |
| Empty, release disabled | [1440](screenshots/central-1440.png) | [820](screenshots/central-820.png) | [390](screenshots/central-390.png) |
| Synthetic demonstration only | [1440](screenshots/synthetic-1440.png) | [820](screenshots/synthetic-820.png) | [390](screenshots/synthetic-390.png) |

P1 cookie sessions enforce 401 signed out and 403 trainee or supervisor on both
reads. Evaluators see 200 empty, 200 for verified test details, 404 for unknown
runs and 503 for unusable registries. The UI derives accuracy and precision from
complete confusion counts with actual rows and predicted columns. Macro-F1,
recall and intervals come from checked evidence. Matched differences are point
estimates only. The API carries no paired intervals, training curves or run dates.
Neither a source licence nor code review grants aggregate publication. Both
registries remain empty. Keep all predictions, checkpoints, raw files and
participant diagnostics outside Git and the service.

## Remaining work

[Traceability](traceability.csv), [contributions](contribution_log.csv) and
[AI use](ai_use.csv) record P2 evidence. Open owner-labelled issues at review
include #20 source checks, #21 shared freeze, #27 folds, #30 CNN, #28 and #38
conditional experiments, #29 design, #35 A3 and #36 results assembly.
#27 and #30 have fallback evidence in #44 and #46. Team backlog acceptance
and issue closure are separate. Owner confirmation is required before using real
results in figures or the application. Watch and pilot remain gated. The team
must check AI disclosure, assemble and submit the design PDF due 21 December
2026 and complete the prototype, report and presentation due 21 January 2027.
