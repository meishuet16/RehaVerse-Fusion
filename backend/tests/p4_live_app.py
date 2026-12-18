"""Test-only HTTP server. Never imported by application code."""

import json
import os
from pathlib import Path

from app.core.config import Settings
from app.main import create_app
from app.review.sqlite_backend import SqliteReviewBackend, get_review_backend
from tests.p4_replay_access import enable_test_replay

settings = Settings(
    environment="test",
    database_path=Path(os.environ["P4_TEST_DB"]),
    feature_saved_replay=True,
)
app = create_app(settings)

enable_test_replay(app)


def test_attestation(session_id, reference_id, revision, analysis):
    path = Path(os.environ["P4_TEST_ATTESTATION"])
    allowed = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    return [session_id, reference_id, revision, analysis.binding.analysis_id] in allowed


def test_backend():
    return SqliteReviewBackend(app.state.database, test_attestation)


app.dependency_overrides[get_review_backend] = test_backend
