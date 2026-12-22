"""Consent to saved replay and review (issue #49): recorded at save, owner-revocable, resource-bound."""

from __future__ import annotations

import pytest

from app.core.config import Settings
from app.sessions.consent import CONSENT_VERSION, provenance_verifier
from tests.p1_support import API, REFERENCE_ANGLES, World, sequence_json


@pytest.fixture
def world(settings: Settings) -> World:
    return World(settings.model_copy(update={"feature_saved_replay": True}))


def saved(world: World, *, key: str = "k") -> str:
    """A saved session whose sequences carry the client label APPROVED_RECORDING (never proof)."""
    ref = sequence_json(REFERENCE_ANGLES)
    ref["source"] = "APPROVED_RECORDING"
    binding = world.reference(sequence=ref, capture_fps=30)
    session_id = world.session(binding, key=key)
    attempt = sequence_json(REFERENCE_ANGLES)
    attempt["source"] = "APPROVED_RECORDING"
    assert world.analyse(session_id, sequence=attempt).status_code == 200
    assert world.client("trainee").post(f"{API}/sessions/{session_id}/save").status_code == 200
    return session_id


def consent_rows(world: World) -> list[dict]:
    with world.db.connection() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM session_consents")]


def audit(world: World) -> list[str]:
    with world.db.connection() as conn:
        return [r[0] for r in conn.execute("SELECT action FROM audit_events ORDER BY rowid")]


def test_saving_records_consent_once(world: World) -> None:
    sid = saved(world)
    rows = consent_rows(world)
    assert len(rows) == 1
    assert rows[0]["session_id"] == sid and rows[0]["consent_version"] == CONSENT_VERSION
    assert rows[0]["revoked_at"] is None
    assert world.client("trainee").post(f"{API}/sessions/{sid}/save").status_code == 200
    assert len(consent_rows(world)) == 1
    assert audit(world).count("CONSENT_GRANTED") == 1


def test_an_unsaved_session_has_no_consent(world: World) -> None:
    sid = world.session()
    world.analyse(sid)
    assert consent_rows(world) == []
    assert world.client("trainee").get(f"{API}/sessions/{sid}/consent").status_code == 404
    assert world.client("trainee").post(f"{API}/sessions/{sid}/consent/revoke").status_code == 404


def test_only_the_owner_reads_or_revokes_consent(world: World) -> None:
    sid = saved(world)
    url = f"{API}/sessions/{sid}/consent"
    owner = world.client("trainee").get(url)
    assert owner.status_code == 200
    assert owner.json()["data"]["active"] is True
    for name in ("supervisor", "other_trainee", "other_supervisor", "evaluator"):
        assert world.client(name).get(url).status_code == 404, name
        assert world.client(name).post(f"{url}/revoke").status_code == 404, name
    assert world.client().get(url).status_code == 401
    assert world.client().post(f"{url}/revoke").status_code == 401
    assert consent_rows(world)[0]["revoked_at"] is None


def test_revoking_is_recorded_once_and_stays_revoked_after_saving_again(world: World) -> None:
    sid = saved(world)
    first = world.client("trainee").post(f"{API}/sessions/{sid}/consent/revoke").json()["data"]
    assert first["active"] is False and first["revoked_at"]
    again = world.client("trainee").post(f"{API}/sessions/{sid}/consent/revoke").json()["data"]
    assert again["revoked_at"] == first["revoked_at"]
    assert world.client("trainee").post(f"{API}/sessions/{sid}/save").status_code == 200
    assert world.client("trainee").get(f"{API}/sessions/{sid}/consent").json()["data"]["active"] is False
    assert audit(world).count("CONSENT_REVOKED") == 1


def test_replay_opens_with_consent_and_closes_when_it_is_withdrawn(world: World) -> None:
    sid = saved(world)
    url = f"{API}/sessions/{sid}/replay"
    for name in ("trainee", "supervisor"):
        assert world.client(name).get(url).status_code == 200, name
    world.client("trainee").post(f"{API}/sessions/{sid}/consent/revoke")
    for name in ("trainee", "supervisor"):
        response = world.client(name).get(url)
        assert response.status_code == 503, name
        assert "landmarks" not in response.text and '"data"' not in response.text
    # Someone who may not see the session still gets the same 404 as for a missing one.
    for name in ("other_trainee", "other_supervisor", "evaluator"):
        assert world.client(name).get(url).status_code == 404, name
    assert world.client().get(url).status_code == 401


def test_a_session_saved_without_a_consent_record_stays_closed(world: World) -> None:
    sid = saved(world)
    with world.db.transaction() as conn:
        conn.execute("DELETE FROM session_consents")
    assert world.client("trainee").get(f"{API}/sessions/{sid}/replay").status_code == 503


def test_an_unsaved_session_is_left_to_the_route(world: World) -> None:
    sid = world.session()
    world.analyse(sid)
    assert world.client("trainee").get(f"{API}/sessions/{sid}/replay").status_code == 409


def test_review_follows_consent(world: World) -> None:
    sid = saved(world)
    url = f"{API}/sessions/{sid}/reviews"
    supervisor = world.client("supervisor")
    assert supervisor.get(url).status_code == 200
    world.client("trainee").post(f"{API}/sessions/{sid}/consent/revoke")
    assert supervisor.get(url).status_code == 409
    assert world.client("trainee").get(url).status_code == 409


def test_verifier_is_bound_to_the_exact_session_and_reference(world: World) -> None:
    from app.core.shared_contract import shared

    sid = saved(world, key="a")
    other = saved(world, key="b")
    view = shared.AnalysisView.model_validate(
        world.client("trainee").get(f"{API}/sessions/{sid}/replay").json()["data"]
    )
    verify = provenance_verifier(world.db)
    ref_id, revision = view.binding.reference_id, view.binding.reference_revision
    assert verify(sid, ref_id, revision, view) is True
    assert verify(other, ref_id, revision, view) is False  # analysis belongs to another session
    assert verify(sid, "other-reference", revision, view) is False
    assert verify(sid, ref_id, revision + 1, view) is False


def test_deleting_a_session_removes_its_consent(world: World) -> None:
    sid = saved(world)
    assert world.client("trainee").delete(f"{API}/sessions/{sid}").status_code == 200
    assert consent_rows(world) == []
