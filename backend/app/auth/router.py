"""``/auth`` routes: cookie login, logout and the current identity. Owner: P1."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from app.api.deps import SESSION_COOKIE, CurrentActorDep, DatabaseDep, SettingsDep, require_trusted_origin
from app.auth import service
from app.auth.throttle import LoginThrottle
from app.core.errors import AppError
from app.core.responses import Envelope, envelope

router = APIRouter(prefix="/auth", tags=["auth"], dependencies=[Depends(require_trusted_origin)])


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    login: str = Field(min_length=1, max_length=254)
    password: str = Field(min_length=1, max_length=1024)


class Identity(BaseModel):
    pseudonym: str
    role: service.Role


class LoggedOut(BaseModel):
    logged_out: bool


@router.post("/login", response_model=Envelope[Identity])
def login(
    body: LoginRequest, request: Request, response: Response, db: DatabaseDep, settings: SettingsDep
) -> Envelope[Identity]:
    ttl = settings.auth_session_minutes * 60
    throttle: LoginThrottle = request.app.state.login_throttle
    address = request.client.host if request.client else "unknown"
    wait = throttle.retry_after(address, body.login)
    if wait:
        raise AppError(
            "TOO_MANY_REQUESTS",
            "Too many failed sign-in attempts. Try again later.",
            status_code=429,
            headers={"Retry-After": str(wait), "Cache-Control": "no-store"},
        )
    result = service.login(db, body.login, body.password, ttl)
    if result is None:
        throttle.record_failure(address, body.login)
        raise AppError("UNAUTHENTICATED", "Incorrect login or password.", status_code=401)
    throttle.record_success(address, body.login)
    token, actor = result
    previous = request.cookies.get(SESSION_COOKIE)
    if previous:
        service.logout(db, previous)
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=ttl,
        path="/api",
        httponly=True,
        samesite="strict",
        secure=settings.environment == "production",
    )
    response.headers["Cache-Control"] = "no-store"
    return envelope(Identity(pseudonym=actor.pseudonym, role=actor.role))


@router.post("/logout", response_model=Envelope[LoggedOut])
def logout(request: Request, response: Response, db: DatabaseDep) -> Envelope[LoggedOut]:
    token = request.cookies.get(SESSION_COOKIE)
    if token:
        service.logout(db, token)
    response.delete_cookie(SESSION_COOKIE, path="/api")
    return envelope(LoggedOut(logged_out=True))


@router.get("/me", response_model=Envelope[Identity])
def me(actor: CurrentActorDep) -> Envelope[Identity]:
    return envelope(Identity(pseudonym=actor.pseudonym, role=actor.role))
