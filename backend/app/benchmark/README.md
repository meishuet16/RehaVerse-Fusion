# backend/app/benchmark (owner P2, Lee Mei Shuet)

Read-only API for permitted, verified **aggregate** benchmark runs published by `ml/`.
It never imports user sessions, `ml/` code or ML libraries, never reads `ml/data` or
`ml/artifacts`, never serves fabricated metrics, and never presents offline research
results as trainee feedback (`Analysis.learned_result` stays null).

| Module | Purpose |
|---|---|
| `repository.py` | Bounded, fail-closed reader of `docs/experiments/` evidence (allowlist index, permission registry, path and schema checks) |
| `mapping.py` | Maps to the shared `BenchmarkRun` (contract unchanged) with stable metric names |
| `router.py` | `GET /benchmark/runs`, `GET /benchmark/runs/{run_id}` |

## Phase E integration status

The feature is tested with the app factory under a test-only mount. Production
registration and access policy remain with P1 under [issue 36](https://github.com/meishuet16/RehaVerse-Fusion/issues/36).
The unmodified central application returns 404. The local Phase D evaluation
remains private. Both release registries are empty by decision.

The file-backed registry persists across application restarts. No database migration
is needed. The publisher and API check optional permission constraints
`dataset_fingerprint`, `split_hash`, `commit` and `run_ids` when present.
Changing or revoking a grant applies on the next read. Duplicate JSON keys are
rejected. Responses for successful reads use Cache-Control no-store.
The P2 API client bounds requests at 15 seconds and preserves caller cancellation.
An empty list means no eligible publication. A missing registry returns 503.

## Evidence served

A run is served only if **all** of these hold:

1. Its folder is listed in `docs/experiments/p2/published_runs.json`. Adding a folder is a
   reviewed commit, made after `python ml/scripts/p2_evaluate.py validate` passes.
2. Its `manifest.json` is `COMPLETED`, `is_synthetic: false`, for `KIMORE_CTS_REGRESSION`
   (dataset `KIMORE`) or `UIPRMD_M07_BINARY` (dataset `UIPRMD`).
3. Its `permission_id` is `GRANTED` for that dataset in `docs/experiments/p2/permissions.json`.
4. It passes the field checks:
   - hex commit, integer seed, one to three limitations using the publisher’s approved wording;
   - split and task identical in `evidence.json`;
   - positive, consistent coverage;
   - finite metrics valid for the task. Each interval requires both bounds and a point within them.
5. Its `run_id` is unique, and its folder name is the `run_id` with `/` replaced by `__`.

Path safety: folder names are pattern-checked, paths must resolve inside the evidence root,
symlinks and junctions are refused, files are capped at 256 KiB and the index at 200
entries. Rejected records are logged as `benchmark_record_rejected` with a reason code and
index position only.

## Endpoint behaviour (examples use placeholders, not results)

```
GET /api/v1/benchmark/runs
200 {"data": [], "request_id": "<id>"}                     # nothing published (current state)
200 {"data": [<BenchmarkRun>, ...], "request_id": "<id>"}   # sorted by task_id, run_id

GET /api/v1/benchmark/runs/<run>/<model>
200 {"data": {"run_id": "<run>/<model>", "task_id": "UIPRMD_M07_BINARY", "dataset": "UIPRMD",
              "dataset_version": "<version>", "split_id": "uiprmd_m07_subject5fold_v2",
              "model": "<model>", "commit": "<sha>", "seed": <int>,
              "metrics": {"macro_f1": <x>, "macro_f1_ci_lower": <x>, "macro_f1_ci_upper": <x>, ...},
              "coverage": "<n> recordings from <n> subjects, 5 subject-grouped out-of-fold test folds",
              "status": "COMPLETED", "artifact_ref": "docs/experiments/<run>__<model>/",
              "limitations": ["..."]}, "request_id": "<id>"}
404 {"error": {"code": "NOT_FOUND", ...}, "request_id": "<id>"}                       # unknown / excluded id
503 {"error": {"code": "BENCHMARK_EVIDENCE_UNAVAILABLE", ...}, "request_id": "<id>"}  # index/registry unreadable
405 METHOD_NOT_ALLOWED for any write method
```

Metric names:

- **KIMORE:** `mae`, `mae_ci_lower` and `mae_ci_upper` (in cTS units), always present;
  optionally `rmse` (+ CI), `mean_signed_error` and `mae_subject_weighted`.
- **UI-PRMD:** `macro_f1` (+ CI), always present; `recall_correct` and `recall_suboptimal`
  (+ CI) when that class was present.

The CIs are 95% subject-cluster bootstrap intervals over fixed out-of-fold predictions.
KIMORE and UI-PRMD metrics must never share a chart axis.

## P1 registration handoff (to review and apply; not applied by P2)

Minimal patch for `backend/app/api/router.py`:

```diff
 from app.api import health
+from app.benchmark import router as benchmark
 from app.references import router as references
@@
 api_router.include_router(references.router)
+api_router.include_router(benchmark.router)
 # P1: sessions.router            (/sessions, capture, analyse, save, delete)
 # P4: review.router              (/sessions/{id}/reviews), replay.router (/sessions/{id}/replay)
-# P2: benchmark.router           (/benchmark/runs)
```

Requirements and decisions for P1:

- **Packaging:** the default evidence root is `<repo>/docs/experiments`, resolved from the
  package location. A deployment must ship `docs/experiments/p2/published_runs.json`,
  `docs/experiments/p2/permissions.json` and each listed folder. If they are absent, the
  endpoints return `503`; the app still starts and `/health/ready` is unaffected.
- **Configuration (optional):** to make the root configurable, P1 may add a `Settings`
  field and override `get_benchmark_repository` with it. P2 has not edited `config.py`.
- **Authorization:** authentication exists. Confirm evaluator versus public access
  with P1 before central registration. Preserve shared authentication and orchestration.
- **API docs:** after registering, move `GET /benchmark/runs[/{id}]` from "Planned" to
  "Implemented" in `docs/api/API.md` (P1-owned).
- **Review:** P1 reviews the patch. After applying it, run the backend tests and confirm:
  - `GET /api/v1/benchmark/runs` returns `200` with `"data": []`;
  - `GET /api/v1/benchmark/runs/x/y` returns `404`;
  - then delete `test_central_app_does_not_register_benchmark_yet`, or invert it to assert `200`.

Verification commands (from `backend/`):

```
python -m pytest tests/test_benchmark_repository.py tests/test_benchmark_mapping.py tests/test_benchmark_api.py tests/test_benchmark_security.py tests/test_benchmark_integration.py
python -m ruff check app tests
```

## Proposed narrow contract extension (not implemented, needs approval)

The existing metrics map carries pooled confusion_00 through confusion_11 as counts.
The publish-v2 reader verifies the canonical manifest digest and evaluation version,
and checks dataset fingerprints, split hashes and coverage across comparison groups.
Per-fold aggregates, residual quantiles and paired differences exist in
each `evidence.json` but are **not exposed**, because `BenchmarkRun` has no field for them.
Proposal: add an optional, backward-compatible `GET /benchmark/runs/{run_id}/evidence`
returning a new `BenchmarkEvidence` model:

- `per_fold` (suppressed cells reported as null);
- verified run dates, configuration, resource use and aggregate learning curves,
- `paired_differences`;
- `bootstrap` (method, `n_boot`, seed).

This needs approval from all contract owners (D-07) before the Research Lab draws those
charts. Until then, those charts are omitted.
