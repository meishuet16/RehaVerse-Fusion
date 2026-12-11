# Privacy, security and responsible AI

Movement data can be sensitive. This document separates what is **in place now** from
what is **planned**. Nothing here claims a control is operational unless it is.

## In place (Phase 0)

| Control | How |
|---|---|
| No raw video | No route accepts video; `raw_video_storage_enabled` is fixed to `False`; test `test_no_route_accepts_raw_video` |
| Local only | No cloud services, analytics or external fonts/CDNs; CORS limited to local dev origins |
| Safe errors | Structured errors without tracebacks or echoed input values (tested) |
| Minimal logs | One JSON line per request: method, path (no query), status, duration, request id. No bodies or identities |
| Secrets hygiene | `.env*` ignored; only `.env.example` files with safe defaults are committed |
| Data hygiene | `.gitignore` excludes databases, videos, recordings, participant data, datasets, weights, device logs, `_requirements/` |
| Gated features off | `feature_watch_import` and `feature_live_classifier` fixed to `False` |
| Input validation | Contract models: finite numbers only, monotonic timestamps, bounded ranges, unknown fields rejected |
| Honest UI | Empty/unavailable states, no fabricated results; supervisor workspace not rendered without identity |

## Planned (owners)

| Control | Requirement | Owner |
|---|---|---|
| Authenticated local accounts, session-level access control | S-N02, A7 | P1 |
| Server-derived identities; deny unassigned reviewers | S-N02, A7 | P1 + P4 |
| Pseudonymous IDs; identity linkage stored separately | S-N03 | P1 |
| Safe deletion of linked records; retention ≤ 30 days after assessment or on eligible withdrawal | S-N03, A7 | P1 + P4 |
| Append-only review audit trail | S-F05, A7 | P4 |
| Traceable feedback sources and visible uncertainty | S-F03 | P3 + P4 |
| Unassessable inputs never produce priorities | S-F03, A2 | P3 |
| Request size limits and idempotency keys on capture/save | Contract §4 | P1 |
| Fairness analysis (viewpoint, lighting, clothing/occlusion) where permitted | S-N07 | P2 + P3 |

## Responsible AI boundaries

- Outputs describe differences from an approved reference and a *review priority*,
  never diagnosis, safety, recovery, correctness, prescription or intensity.
- A supervisor can annotate, correct or dismiss any automated statement; originals
  are preserved.
- Offline benchmark results are labelled as research results on public datasets and
  are never shown as feedback to a trainee.
- No human data collection without the lecturer-approved protocol and consenting
  adults; synthetic fixtures are used for development.
