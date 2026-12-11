"""Dependency-injection providers shared by all routers. Owner: P1."""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request

from app.core.config import Settings
from app.db.connection import Database


def get_settings_dep(request: Request) -> Settings:
    return request.app.state.settings


def get_database(request: Request) -> Database:
    return request.app.state.database


SettingsDep = Annotated[Settings, Depends(get_settings_dep)]
DatabaseDep = Annotated[Database, Depends(get_database)]

# Future (P1): CurrentActorDep resolving the authenticated identity server-side.
# Feature routers must derive trainee/reviewer IDs from it, never from the request body.
