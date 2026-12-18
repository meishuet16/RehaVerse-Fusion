"""Isolated synthetic test override. Never registered by application code."""

from app.replay.consent_gate import require_saved_replay_consent


def allow_test_replay():
    return None


def enable_test_replay(app):
    app.dependency_overrides[require_saved_replay_consent] = allow_test_replay
