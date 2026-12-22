"""SQLite adapter for P4 reviews using P1's database and authorization.

The existing reviews row is also the idempotency receipt. No second store is
created. A server-side provenance verifier is required for writes and reads;
without one, client-supplied APPROVED_RECORDING labels cannot authorize review.
"""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import datetime
from typing import Any

from fastapi import Request

from app.api.deps import get_current_actor
from app.auth.service import Actor
from app.core.errors import AppError
from app.core.shared_contract import shared
from app.db.connection import Database
from app.db.helpers import record_audit
from app.references import sequences
from app.references import service as references
from app.review.domain import PlannedReview, ReviewCommand
from app.review.service import (
    ReceiptScope,
    ReviewActor,
    ReviewReceiptRecord,
    ReviewResource,
    ReviewStoreConflict,
    ReviewStoreUnavailable,
    ReviewVisibility,
)
from app.sessions.access import readable_session

# The owner must supply a server-verified consent/provenance decision. Labels
# from the submitted sequence alone never establish this decision.
ProvenanceVerifier = Callable[[str, str, int, Any], bool]


class SqliteReviewBackend:
    def __init__(self, database: Database, provenance: ProvenanceVerifier | None = None):
        self.database = database
        self.provenance = provenance

    @contextmanager
    def transaction(self, *, write: bool) -> Iterator[SqliteReviewTransaction]:
        # P1's IMMEDIATE transaction serializes assignment, identity and revision
        # checks with writes. Use the same lock for reads until a snapshot-aware
        # P1 identity resolver is available.
        try:
            with self.database.transaction() as conn:
                yield SqliteReviewTransaction(conn, self.provenance)
        except sqlite3.Error as exc:
            raise ReviewStoreUnavailable("Database transaction failed") from exc


class SqliteReviewTransaction:
    def __init__(self, conn: sqlite3.Connection, provenance: ProvenanceVerifier | None):
        self.conn = conn
        self.provenance = provenance

    def resolve_actor(self, request_context: object) -> ReviewActor | None:
        if not isinstance(request_context, Request):
            return None
        try:
            actor = get_current_actor(request_context)
        except AppError as exc:
            if exc.status_code == 401:
                return None
            raise
        return ReviewActor(actor.actor_id, actor.role, actor.pseudonym)

    def load_authorized(self, session_id: str, actor: ReviewActor, *, write: bool) -> ReviewResource | None:
        # This adapter checks resource visibility for both operations. ReviewService
        # rejects non-supervisor writes before calling this method. The write flag
        # is part of the shared transaction protocol and does not grant access.
        try:
            session = readable_session(
                self.conn, Actor(actor.actor_id, actor.role, actor.pseudonym or ""), session_id
            )
        except AppError as exc:
            if exc.status_code == 404:
                return None
            raise
        if session["status"] != "SAVED":
            return None
        row = self.conn.execute("SELECT * FROM analyses WHERE session_id = ?", (session_id,)).fetchone()
        attempt = self.conn.execute(
            "SELECT data FROM pose_sequences WHERE session_id = ?", (session_id,)
        ).fetchone()
        ref = references.load(self.conn, session["reference_id"], session["reference_revision"])
        if row is None or attempt is None or ref is None or row["status"] != "ANALYSED":
            return None
        try:
            analysis = shared.AnalysisView.model_validate_json(
                # Validate the complete immutable snapshot with its original sequences.
                json.dumps(
                    {
                        **json.loads(row["snapshot"]),
                        "reference": ref.sequence.model_dump(mode="json"),
                        "attempt": sequences.load(attempt["data"]).model_dump(mode="json"),
                    }
                )
            )
        except (ValueError, TypeError) as exc:
            raise ReviewStoreUnavailable("Invalid stored analysis") from exc
        try:
            verified = (
                ref.approval_status == "APPROVED"
                and self.provenance is not None
                and self.provenance(session_id, ref.reference_id, ref.revision, analysis) is True
            )
        except Exception as exc:
            raise ReviewStoreUnavailable("Provenance verification failed") from exc
        revision = self.conn.execute(
            "SELECT COUNT(*) FROM reviews WHERE session_id = ?", (session_id,)
        ).fetchone()[0]
        return ReviewResource(
            session_id=session_id,
            owner_id=session["trainee_id"],
            assigned=actor.role == "SUPERVISOR",  # readable_session checked assignment
            saved=True,
            deleted=False,
            analysis_id=row["analysis_id"],
            reference_id=session["reference_id"],
            reference_revision=session["reference_revision"],
            exercise_id=session["exercise_id"],
            reference_approved=verified,
            analysis=analysis,
            revision=revision,
        )

    @staticmethod
    def _plan(row: sqlite3.Row) -> PlannedReview:
        command = ReviewCommand(
            action=row["action"],
            statement_id=row["statement_id"],
            text=row["text"],
            reason=row["reason"],
            expected_revision=row["expected_revision"],
            idempotency_key=row["idempotency_key"],
            analysis_id=row["analysis_id"],
            reference_revision=row["reference_revision"],
            supersedes_id=row["supersedes_id"],
        )
        return PlannedReview(
            event_id=row["event_id"],
            session_id=row["session_id"],
            analysis_id=row["analysis_id"],
            reference_revision=row["reference_revision"],
            actor_id=row["reviewer_id"],
            sequence=row["sequence"],
            created_at=datetime.fromisoformat(row["created_at"]),
            command=command,
            fingerprint=row["fingerprint"],
            version=row["version"],
        )

    def load_history(self, session_id: str) -> tuple[PlannedReview, ...]:
        return tuple(
            self._plan(r)
            for r in self.conn.execute(
                "SELECT * FROM reviews WHERE session_id = ? ORDER BY sequence", (session_id,)
            )
        )

    def visibility(self, actor: ReviewActor, resource: ReviewResource) -> ReviewVisibility:
        rows = self.conn.execute(
            "SELECT DISTINCT a.actor_id, a.pseudonym FROM actors a "
            "JOIN reviews r ON r.reviewer_id = a.actor_id WHERE r.session_id = ?",
            (resource.session_id,),
        )
        # Trainees see no review text until P1 approves a disclosure policy.
        return ReviewVisibility({r["actor_id"]: r["pseudonym"] for r in rows}, frozenset())

    def get_receipt(self, scope: ReceiptScope) -> ReviewReceiptRecord | None:
        if scope.operation != "review.submit":
            return None
        row = self.conn.execute(
            "SELECT r.*, a.pseudonym FROM reviews r JOIN actors a ON a.actor_id = r.reviewer_id "
            "WHERE r.session_id = ? AND r.reviewer_id = ? AND r.idempotency_key = ?",
            (scope.session_id, scope.actor_id, scope.key),
        ).fetchone()
        if row is None:
            return None
        plan = self._plan(row)
        return ReviewReceiptRecord(scope, plan.fingerprint, plan, row["pseudonym"])

    def append_review(self, plan: PlannedReview, *, expected_revision: int) -> None:
        current = self.conn.execute(
            "SELECT COUNT(*) FROM reviews WHERE session_id = ?", (plan.session_id,)
        ).fetchone()[0]
        if current != expected_revision or plan.sequence != current + 1:
            raise ReviewStoreConflict("Revision changed")
        c = plan.command
        try:
            self.conn.execute(
                "INSERT INTO reviews (event_id, session_id, analysis_id, reference_revision, reviewer_id, "
                "sequence, action, statement_id, text, reason, expected_revision, idempotency_key, "
                "fingerprint, "
                "supersedes_id, version, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    plan.event_id,
                    plan.session_id,
                    plan.analysis_id,
                    plan.reference_revision,
                    plan.actor_id,
                    plan.sequence,
                    c.action,
                    c.statement_id,
                    c.text,
                    c.reason,
                    c.expected_revision,
                    c.idempotency_key,
                    plan.fingerprint,
                    c.supersedes_id,
                    plan.version,
                    plan.created_at.isoformat(),
                ),
            )
        except sqlite3.IntegrityError as exc:
            raise ReviewStoreConflict("Review constraint failed") from exc
        record_audit(self.conn, "REVIEW_ADDED", actor_id=plan.actor_id, session_id=plan.session_id)

    def store_receipt(self, receipt: ReviewReceiptRecord) -> None:
        # The append already stores the immutable key, fingerprint and result.
        stored = self.get_receipt(receipt.scope)
        if stored != receipt:
            raise ReviewStoreUnavailable("Receipt does not match committed review")


def get_review_backend(request: Request) -> SqliteReviewBackend:
    database = request.app.state.database
    # Local import: app.sessions.consent imports app.sessions.access, which imports app.review.domain.
    from app.sessions.consent import provenance_verifier

    return SqliteReviewBackend(database, provenance_verifier(database))
