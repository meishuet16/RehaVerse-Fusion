# Acceptance tests (coordinated by P4, executed by all)

Acceptance criteria A1–A8 come from the shared project specification §6. Nothing
here has been executed yet. Record each run as evidence (command, commit, fixture or
approved input, raw output, pass/fail, owner, reviewer) — failed runs included.

| ID | Criterion (summary) | Owner | Status |
|---|---|---|---|
| A1 | 10/10 camera-only runs (5 per exercise): both replays, saved summary, reviewer annotates | P1 + P4 | NOT_STARTED |
| A2 | Fault handling: camera denial, occlusion, out-of-frame, missing reference, unsupported exercise | P1 + P3 | NOT_STARTED |
| A3 | Fuzzy fixtures (LOW/MEDIUM/HIGH) + held-out fuzzy vs crisp on raw m07 | P3 | NOT_STARTED |
| A4 | Both replay modes; 1.5 s pause recovered within ±0.5 s on original timing | P4 | NOT_STARTED |
| A5 | KIMORE mean / Ridge / 1D CNN, MAE + subject-bootstrap CI (or m07 fallback) | P2 | NOT_STARTED |
| A6 | Conditional Watch sync and fusion (gate 21 Dec 2026) | P3 / P2 | GATED |
| A7 | Raw video off, unauthorised review denied, deletion clears linked records, traceable review | P1 + P4 | NOT_STARTED |
| A8 | Conditional live classifier (gate 21 Dec 2026) | P2 / P3 | GATED |
