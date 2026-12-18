"""Dependency-injection providers shared by all routers. Owner: P1."""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request

from app.auth import service
from app.auth.service import Actor
from app.core.config import Settings
from app.core.errors import AppError
from app.db.connection import Database


def get_settings_dep(request: Request) -> Settings:
    return request.app.state.settings


def get_database(request: Request) -> Database:
    return request.app.state.database


SettingsDep = Annotated[Settings, Depends(get_settings_dep)]
DatabaseDep = Annotated[Database, Depends(get_database)]

SESSION_COOKIE = "rehaverse_session"
_SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})


def require_trusted_origin(request: Request) -> None:
    """CSRF defence in depth on top of SameSite=Strict: browsers send Origin on unsafe requests."""
    origin = request.headers.get("origin")
    if request.method in _SAFE_METHODS or origin is None:
        return
    own = f"{request.url.scheme}://{request.url.netloc}"
    if origin != own and origin not in request.app.state.settings.cors_origins:
        raise AppError("FORBIDDEN", "This origin is not allowed.", status_code=403)


def get_current_actor(request: Request) -> Actor:
    """Resolve the signed-in actor from the session cookie, or fail with 401.

    Feature routers derive trainee and reviewer IDs from this, never from the request body.
    """
    require_trusted_origin(request)
    token = request.cookies.get(SESSION_COOKIE)
    actor = service.resolve(request.app.state.database, token) if token else None
    if actor is None:
        raise AppError("UNAUTHENTICATED", "Sign in to continue.", status_code=401)
    return actor


CurrentActorDep = Annotated[Actor, Depends(get_current_actor)]


def require_evaluator(actor: CurrentActorDep) -> Actor:
    """Benchmark evidence is for evaluators only; trainees and supervisors get 403."""
    if actor.role != "EVALUATOR":
        raise AppError("FORBIDDEN", "Your role cannot perform this action.", status_code=403)
    return actor
