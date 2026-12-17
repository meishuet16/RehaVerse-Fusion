"""Reference revisions: create, approve, withdraw and read. Owner: P1.

Routes are supervisor-gated in the router; this service enforces revision rules.
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from typing import Any

from app.auth.service import Actor
from app.contracts.models import ExerciseId, QualityStatus, SequenceSource
from app.core.errors import AppError
from app.core.shared_contract import shared
from app.db.connection import Database
from app.db.helpers import new_id, record_audit, utc_now
from app.perception import default_quality_config, validate_sequence
from app.references import sequences


def not_found() -> AppError:
    return AppError("NOT_FOUND", "The requested resource was not found.", status_code=404)


def forbidden() -> AppError:
    return AppError("FORBIDDEN", "Your role cannot perform this action.", status_code=403)


@dataclass(frozen=True)
class StoredReference:
    reference_id: str
    revision: int
    exercise_id: str
    approval_status: str
    provenance: str
    capture_fps: float | None
    up_vector: tuple[float, float, float] | None
    sequence: Any


def _summary(row: sqlite3.Row, source: str) -> dict[str, Any]:
    return {
        "reference_id": row["reference_id"],
        "revision": row["revision"],
        "exercise_id": row["exercise_id"],
        "approval_status": row["approval_status"],
        "name": row["name"],
        "provenance": row["provenance"],
        "source": source,
        "quality_config_version": row["quality_config_version"],
        "approved_at": row["approved_at"],
    }


_SELECT = (
    "SELECT r.*, p.data FROM reference_revisions r "
    "JOIN pose_sequences p ON p.reference_id = r.reference_id AND p.reference_revision = r.revision "
)


def _row(conn: sqlite3.Connection, reference_id: str, revision: int) -> sqlite3.Row | None:
    return conn.execute(
        _SELECT + "WHERE r.reference_id = ? AND r.revision = ?", (reference_id, revision)
    ).fetchone()


def load(conn: sqlite3.Connection, reference_id: str, revision: int) -> StoredReference | None:
    row = _row(conn, reference_id, revision)
    if row is None:
        return None
    profile = json.loads(row["capture_profile"])
    up = profile["up_vector"]
    return StoredReference(
        reference_id=row["reference_id"],
        revision=row["revision"],
        exercise_id=row["exercise_id"],
        approval_status=row["approval_status"],
        provenance=row["provenance"],
        capture_fps=profile["capture_fps"],
        up_vector=tuple(up) if up is not None else None,
        sequence=sequences.load(row["data"]),
    )


def latest_approved_revision(conn: sqlite3.Connection, reference_id: str) -> int | None:
    return conn.execute(
        "SELECT MAX(revision) FROM reference_revisions "
        "WHERE reference_id = ? AND approval_status = 'APPROVED'",
        (reference_id,),
    ).fetchone()[0]


def _check_quality(sequence: Any, exercise_id: str, capture_fps: float | None) -> str:
    """Run P3's gate on a candidate reference. Returns the quality config version."""
    sequences.check_bounds(sequence)
    config = default_quality_config()
    pose = sequences.to_pose_sequence(sequence, capture_fps)
    quality = validate_sequence(pose, ExerciseId(exercise_id), config)
    reasons = list(quality.reason_codes) if quality.status != QualityStatus.ASSESSABLE else []
    if pose.source != SequenceSource.SYNTHETIC and capture_fps != config.nominal_fps:
        reasons.append("CADENCE_UNVERIFIED")
    if reasons:
        raise AppError(
            "INVALID_DATA",
            "The reference recording does not pass the quality policy.",
            status_code=422,
            details={"reason_codes": reasons},
        )
    return config.version


def create(db: Database, actor: Actor, body: Any) -> dict[str, Any]:
    exercise = body.exercise_id.value
    config_version = _check_quality(body.sequence, exercise, body.capture_fps)
    profile = json.dumps({"capture_fps": body.capture_fps, "up_vector": body.up_vector})
    with db.transaction() as conn:
        if body.reference_id is None:
            reference_id, revision = new_id(), 1
        else:
            reference_id = body.reference_id
            rows = conn.execute(
                "SELECT revision, exercise_id, created_by FROM reference_revisions WHERE reference_id = ?",
                (reference_id,),
            ).fetchall()
            if not rows or any(row["created_by"] != actor.actor_id for row in rows):
                raise not_found()
            if rows[0]["exercise_id"] != exercise:
                raise AppError(
                    "INVALID_DATA",
                    "A new revision must keep the exercise of its reference.",
                    status_code=422,
                    details={"reason_codes": ["EXERCISE_MISMATCH"]},
                )
            revision = max(row["revision"] for row in rows) + 1
        conn.execute(
            "INSERT INTO reference_revisions (reference_id, revision, exercise_id, approval_status, name, "
            "provenance, capture_profile, quality_config_version, created_by, created_at) "
            "VALUES (?, ?, ?, 'DRAFT', ?, ?, ?, ?, ?, ?)",
            (
                reference_id,
                revision,
                exercise,
                body.name,
                body.provenance,
                profile,
                config_version,
                actor.actor_id,
                utc_now(),
            ),
        )
        conn.execute(
            "INSERT INTO pose_sequences (sequence_id, reference_id, reference_revision, data) "
            "VALUES (?, ?, ?, ?)",
            (new_id(), reference_id, revision, sequences.dump(body.sequence)),
        )
        row = _row(conn, reference_id, revision)
    return _summary(row, body.sequence.source)


def _owned_row(conn: sqlite3.Connection, actor: Actor, reference_id: str, revision: int) -> sqlite3.Row:
    row = _row(conn, reference_id, revision)
    if row is None or (row["approval_status"] == "DRAFT" and row["created_by"] != actor.actor_id):
        raise not_found()
    if row["created_by"] != actor.actor_id:
        raise forbidden()
    return row


def approve(db: Database, actor: Actor, reference_id: str, revision: int) -> dict[str, Any]:
    with db.transaction() as conn:
        row = _owned_row(conn, actor, reference_id, revision)
        sequence = sequences.load(row["data"])
        if row["approval_status"] == "WITHDRAWN":
            raise AppError("CONFLICT", "A withdrawn revision cannot be approved.", status_code=409)
        if row["approval_status"] == "DRAFT":
            fps = json.loads(row["capture_profile"])["capture_fps"]
            if _check_quality(sequence, row["exercise_id"], fps) != row["quality_config_version"]:
                raise AppError(
                    "CONFLICT", "The quality policy changed. Create a new revision.", status_code=409
                )
            conn.execute(
                "UPDATE reference_revisions "
                "SET approval_status = 'APPROVED', approved_by = ?, approved_at = ? "
                "WHERE reference_id = ? AND revision = ?",
                (actor.actor_id, utc_now(), reference_id, revision),
            )
            record_audit(conn, "REFERENCE_APPROVED", actor_id=actor.actor_id)
            row = _row(conn, reference_id, revision)
    return _summary(row, sequence.source)


def withdraw(db: Database, actor: Actor, reference_id: str, revision: int) -> dict[str, Any]:
    with db.transaction() as conn:
        row = _owned_row(conn, actor, reference_id, revision)
        if row["approval_status"] == "DRAFT":
            raise AppError("CONFLICT", "Only an approved revision can be withdrawn.", status_code=409)
        if row["approval_status"] == "APPROVED":
            conn.execute(
                "UPDATE reference_revisions SET approval_status = 'WITHDRAWN' "
                "WHERE reference_id = ? AND revision = ?",
                (reference_id, revision),
            )
            record_audit(conn, "REFERENCE_WITHDRAWN", actor_id=actor.actor_id)
            row = _row(conn, reference_id, revision)
    return _summary(row, sequences.load(row["data"]).source)


def list_compatible(db: Database, actor: Actor, exercise_id: str) -> list[dict[str, Any]]:
    """Latest approved revision of each reference under the current quality policy.

    A supervisor also sees the drafts they created.
    """
    with db.connection() as conn:
        rows = conn.execute(
            _SELECT + "WHERE r.exercise_id = ? AND ("
            "  (r.approval_status = 'APPROVED' AND r.quality_config_version = ? AND r.revision = ("
            "     SELECT MAX(x.revision) FROM reference_revisions x"
            "     WHERE x.reference_id = r.reference_id AND x.approval_status = 'APPROVED'))"
            "  OR (r.approval_status = 'DRAFT' AND r.created_by = ?)"
            ") ORDER BY r.created_at, r.reference_id, r.revision",
            (exercise_id, default_quality_config().version, actor.actor_id),
        ).fetchall()
    return [_summary(row, sequences.load(row["data"]).source) for row in rows]


def view(db: Database, actor: Actor, reference_id: str, revision: int) -> Any:
    with db.connection() as conn:
        row = _row(conn, reference_id, revision)
    if row is None:
        raise not_found()
    visible = row["approval_status"] == "APPROVED" or (
        actor.role == "SUPERVISOR"
        and (row["approval_status"] == "WITHDRAWN" or row["created_by"] == actor.actor_id)
    )
    if not visible:
        raise not_found()
    return shared.ReferenceView(
        reference_id=row["reference_id"],
        revision=row["revision"],
        exercise_id=row["exercise_id"],
        approval_status=row["approval_status"],
        sequence=sequences.load(row["data"]),
        provenance=row["provenance"],
    )
