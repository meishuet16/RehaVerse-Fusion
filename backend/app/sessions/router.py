"""``/sessions`` routes from shared contract v1. Owner: P1.

Review routes (``/sessions/{id}/reviews``) belong to P4 and are not registered here.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from app.api.deps import CurrentActorDep, DatabaseDep
from app.core.responses import Envelope, envelope
from app.core.shared_contract import shared
from app.sessions import analysis, consent, lifecycle, service

router = APIRouter(prefix="/sessions", tags=["sessions"])


@router.get("", response_model=Envelope[list[shared.SessionView]])
def list_sessions(actor: CurrentActorDep, db: DatabaseDep) -> Any:
    return envelope(service.list_sessions(db, actor))


@router.post("", status_code=201, response_model=Envelope[shared.SessionCreated])
def create_session(body: shared.SessionCreate, actor: CurrentActorDep, db: DatabaseDep) -> Any:
    return envelope(service.create(db, actor, body))


@router.get("/{session_id}", response_model=Envelope[shared.SessionView])
def get_session(session_id: str, actor: CurrentActorDep, db: DatabaseDep) -> Any:
    return envelope(service.detail(db, actor, session_id))


@router.post("/{session_id}/analyse", response_model=Envelope[shared.SessionView])
def analyse_session(
    session_id: str, body: shared.AnalysisSubmission, actor: CurrentActorDep, db: DatabaseDep
) -> Any:
    return envelope(analysis.analyse(db, actor, session_id, body))


@router.get("/{session_id}/analysis", response_model=Envelope[analysis.AnalysisSummary])
def get_analysis_summary(session_id: str, actor: CurrentActorDep, db: DatabaseDep) -> Any:
    return envelope(analysis.summary(db, actor, session_id))


@router.post("/{session_id}/save", response_model=Envelope[shared.SessionView])
def save_session(session_id: str, actor: CurrentActorDep, db: DatabaseDep) -> Any:
    return envelope(lifecycle.save(db, actor, session_id))


@router.get("/{session_id}/consent", response_model=Envelope[consent.ConsentView])
def get_consent(session_id: str, actor: CurrentActorDep, db: DatabaseDep) -> Any:
    return envelope(consent.get(db, actor, session_id))


@router.post("/{session_id}/consent/revoke", response_model=Envelope[consent.ConsentView])
def revoke_consent(session_id: str, actor: CurrentActorDep, db: DatabaseDep) -> Any:
    return envelope(consent.revoke(db, actor, session_id))


@router.delete("/{session_id}", response_model=Envelope[shared.DeletionReceipt])
def delete_session(session_id: str, actor: CurrentActorDep, db: DatabaseDep) -> Any:
    return envelope(lifecycle.delete(db, actor, session_id))


# Registered by create_app only when REHAVERSE_FEATURE_SAVED_REPLAY is on. It stays off until P4
# confirms the browser replay DTO and lifts their guard test (tests/replay/test_phase08_saved_policy.py).
replay_router = APIRouter(prefix="/sessions", tags=["sessions"])


@replay_router.get("/{session_id}/replay", response_model=Envelope[shared.AnalysisView])
def get_replay(session_id: str, actor: CurrentActorDep, db: DatabaseDep) -> Any:
    return envelope(analysis.replay(db, actor, session_id))
