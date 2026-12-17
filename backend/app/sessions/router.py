"""``/sessions`` routes from shared contract v1. Owner: P1.

Review routes (``/sessions/{id}/reviews``) belong to P4 and are not registered here.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from app.api.deps import CurrentActorDep, DatabaseDep
from app.core.responses import Envelope, envelope
from app.core.shared_contract import shared
from app.sessions import service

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
