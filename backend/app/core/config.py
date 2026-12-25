"""Central configuration, loaded from environment variables (prefix ``REHAVERSE_``).

See ``backend/.env.example`` for every supported variable. Owner: P1.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
DEFAULT_DB_PATH = BACKEND_DIR / "var" / "rehaverse.db"
MIGRATIONS_DIR = BACKEND_DIR / "migrations"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="REHAVERSE_",
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    environment: Literal["development", "test", "production"] = "development"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    database_path: Path = DEFAULT_DB_PATH
    auto_migrate: bool = Field(
        default=True,
        description="Apply pending SQL migrations at startup (local development convenience).",
    )

    cors_origins: list[str] = Field(
        default_factory=lambda: ["http://localhost:5173", "http://127.0.0.1:5173"],
        description="Browser origins allowed to call the API directly. Local development only.",
    )

    # Privacy defaults [SOURCE: proposal — raw video storage off by default].
    # Fixed to False in this version: no route accepts or stores raw video.
    raw_video_storage_enabled: Literal[False] = False
    retention_days: int = Field(default=30, ge=1, le=30)

    max_body_bytes: int = Field(default=2 * 1024 * 1024, ge=1024, le=16 * 1024 * 1024)

    auth_session_minutes: int = Field(default=120, ge=5, le=720)

    # Sign-in throttling: this many wrong passwords from one address for one login (or three times
    # as many from one address overall) lock further attempts for the lockout period.
    login_max_failures: int = Field(default=5, ge=1, le=50)
    login_lockout_seconds: int = Field(default=900, ge=1, le=86_400)

    # An analysed or rejected attempt the trainee never saved is removed after this long.
    unsaved_session_hours: int = Field(default=24, ge=1, le=168)
    retention_sweep_minutes: int = Field(default=60, ge=1, le=1_440)
    # Audit events hold ids and actions only, never landmarks or names.
    audit_retention_days: int = Field(default=180, ge=30, le=3_650)

    # Gated extensions stay off until their go/no-go decision (21 Dec 2026).
    feature_watch_import: Literal[False] = False
    feature_live_classifier: Literal[False] = False
    feature_3d_replay: Literal[False] = False
    # GET /sessions/{id}/replay. Off until P4 confirms the replay DTO for browser delivery.
    feature_saved_replay: bool = False


@lru_cache
def get_settings() -> Settings:
    return Settings()
