# backend/app/review — owner P4 (Loh Su Ting); persistence and access with P1

Append-only `ReviewEvent`s (NOTE / CORRECT / DISMISS) on saved analyses; original
computed payloads are never overwritten. Reviewer identity is server-derived;
unassigned reviewers are denied.

**Phase 0:** not implemented; no routes registered.
