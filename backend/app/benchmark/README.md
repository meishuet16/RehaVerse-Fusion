# backend/app/benchmark — owner P2 (Lee Mei Shuet)

Serves permitted, verified aggregate `BenchmarkRun` metadata produced by `ml/`
(`GET /benchmark/runs`). Never imports user sessions, never serves fabricated or
placeholder metrics, and never presents offline results as feedback for a trainee.

**Phase 0:** not implemented; no routes registered. Heavy ML dependencies stay in `ml/`.
