# backend/app/sessions — owner P1 (Wong Jia Hui)

Session lifecycle `CREATED → ANALYSED → SAVED` (alt. `UNASSESSABLE`, `ANALYSIS_INCOMPLETE`),
the analysis orchestrator, idempotent save, linked deletion and session-level access control.

| File | Responsibility |
|---|---|
| `router.py` | Shared v1 routes, plus `GET /sessions/{id}/analysis`; `/replay` is behind a flag |
| `access.py` | Owner and assigned-reviewer checks; `review_context` for P4 |
| `service.py` | Create with retry keys, list, detail |
| `orchestrator.py` | P3 gate → (only if it passes) P3 features, P4 pause + DTW, P3 fuzzy → shared `AnalysisView`. No persistence, no algorithms of its own |
| `analysis.py` | Stores the immutable snapshot in one transaction; summary and replay reads |
| `lifecycle.py` | `save` and `delete` |

Rules to keep:

- Resolve every session through `access.py`; identities never come from a request body.
- Nothing is inferred after a failed quality gate.
- `save` never recomputes. A retake is a new session.
- New session-linked tables need `ON DELETE CASCADE`; `test_sessions_save_delete.py`
  checks every table with a `session_id` column.

## Handoff to P4 (review endpoints)

```python
with db.transaction() as conn:
    context = review_context(conn, actor, session_id)  # 404 if the actor may not see it
    # read history from `reviews`, call app.review.domain.plan_review, insert the event
```
