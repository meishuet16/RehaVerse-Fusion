"""A7 privacy check: no raw video, image or audio is captured, sent, stored or logged.

Four layers, each independent: the source never reaches for a recording API, the schema has no
column that could hold media, a real session leaves no media signature in the database files or the
logs, and the API refuses media request bodies and unknown fields.
"""

from __future__ import annotations

import json
import logging
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from tests.p1_support import API, REFERENCE_ANGLES, World, sequence_json

ROOT = Path(__file__).resolve().parents[2]

# Browser and server APIs that record, encode or upload media.
FORBIDDEN_SOURCE = re.compile(
    r"MediaRecorder|\.captureStream\(|\.toBlob\(|\.toDataURL\(|createObjectURL|getDisplayMedia"
    r"|UploadFile|python-multipart|ffmpeg|cv2\.VideoWriter|imageio"
)
# Byte signatures of common media containers and images.
MEDIA_SIGNATURES = {
    "mp4/mov": b"ftyp",
    "webm/mkv": bytes.fromhex("1A45DFA3"),
    "jpeg": bytes.fromhex("FFD8FF"),
    "png": bytes.fromhex("89504E470D0A1A0A"),
    "gif": b"GIF8",
    "riff (avi/wav)": b"RIFF",
    "ogg": b"OggS",
    "data uri": b"data:video",
    "data uri image": b"data:image",
}
SUSPECT_COLUMN = re.compile(r"video|image|audio|media|blob|screenshot|thumbnail|photo", re.I)


def source_files(*roots: str, suffixes: tuple[str, ...]) -> list[Path]:
    skip = {"node_modules", ".venv", "__pycache__", "dist", "tests", "models", "public"}
    return [
        path
        for root in roots
        for path in (ROOT / root).rglob("*")
        if path.suffix in suffixes and path.is_file() and not skip.intersection(path.parts)
    ]


def test_source_has_no_recording_or_upload_api() -> None:
    files = source_files("frontend/src", "backend/app", suffixes=(".ts", ".tsx", ".py"))
    assert len(files) > 50
    # Perception code that only draws on a canvas is fine; recording or encoding it is not.
    hits = [
        f"{path.relative_to(ROOT)}: {match.group(0)}"
        for path in files
        for match in FORBIDDEN_SOURCE.finditer(path.read_text(encoding="utf-8", errors="ignore"))
    ]
    assert hits == []


def test_camera_is_requested_without_audio() -> None:
    stage = (ROOT / "frontend/src/features/perception/CameraStage.tsx").read_text(encoding="utf-8")
    assert "getUserMedia({" in stage and "audio: false" in stage
    assert "audio: true" not in stage


def test_backend_dependencies_have_no_media_or_multipart_library() -> None:
    text = (ROOT / "backend/requirements.txt").read_text(encoding="utf-8").lower()
    for name in ("multipart", "opencv", "ffmpeg", "pillow", "imageio", "moviepy"):
        assert name not in text


def test_settings_cannot_enable_raw_video_storage(settings: Settings) -> None:
    assert settings.raw_video_storage_enabled is False
    with pytest.raises(ValueError):
        Settings(raw_video_storage_enabled=True)  # type: ignore[arg-type]


def test_schema_has_no_column_that_could_hold_media(settings: Settings) -> None:
    world = World(settings)
    with world.db.connection() as conn:
        tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")]
        problems = []
        for table in tables:
            for column in conn.execute(f"PRAGMA table_info({table})"):  # noqa: S608
                if SUSPECT_COLUMN.search(column["name"]) or "BLOB" in (column["type"] or "").upper():
                    problems.append(f"{table}.{column['name']} {column['type']}")
    assert problems == []


def test_a_full_session_leaves_no_media_in_the_database_files_or_logs(
    settings: Settings, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    world = World(settings)
    session = world.session(key="privacy")
    assert world.analyse(session).json()["data"]["status"] == "ANALYSED"
    assert world.client("trainee").post(f"{API}/sessions/{session}/save").status_code == 200

    db = Path(settings.database_path)
    files = [p for p in db.parent.glob(db.name + "*") if p.is_file()]
    assert files
    found = [
        f"{p.name}: {label}"
        for p in files
        for label, signature in MEDIA_SIGNATURES.items()
        if signature in p.read_bytes()
    ]
    assert found == []

    # Stored attempt rows hold landmark coordinates and timing only.
    with world.db.connection() as conn:
        rows = [json.loads(r["data"]) for r in conn.execute("SELECT data FROM pose_sequences")]
    assert rows
    for sequence in rows:
        assert set(sequence) <= {
            "schema_version", "source", "coordinate_space", "pipeline_version",
            "framing_revision", "coordinate_version", "frames",
        }  # fmt: skip
        for frame in sequence["frames"]:
            assert set(frame) == {"frame_index", "t_ms", "detected", "landmarks", "capture_issue"}
            for landmark in frame["landmarks"]:
                assert set(landmark) == {"id", "x", "y", "z", "visibility", "presence"}

    # Logs carry events and ids, never coordinates or frames.
    log_text = "\n".join(record.getMessage() + " " + str(record.__dict__) for record in caplog.records)
    assert "landmarks" not in log_text
    assert '"visibility"' not in log_text
    for label, signature in MEDIA_SIGNATURES.items():
        assert signature.decode("latin-1") not in log_text, label


@pytest.fixture
def api(settings: Settings) -> TestClient:
    return World(settings).client("trainee")


@pytest.mark.parametrize(
    "content_type", ["video/webm", "video/mp4", "image/jpeg", "multipart/form-data; boundary=x"]
)
def test_media_request_bodies_are_refused(api: TestClient, content_type: str) -> None:
    response = api.post(
        f"{API}/sessions",
        content=bytes.fromhex("1A45DFA3") + b"\x00" * 64,
        headers={"Content-Type": content_type},
    )
    assert response.status_code in (415, 422)


def test_an_attempt_cannot_smuggle_a_video_field_or_frame_image(settings: Settings) -> None:
    world = World(settings)
    session = world.session(key="smuggle")
    attempt = sequence_json(REFERENCE_ANGLES)
    attempt["video"] = "data:video/webm;base64,AAAA"
    assert world.analyse(session, sequence=attempt).status_code == 422
    attempt = sequence_json(REFERENCE_ANGLES)
    attempt["frames"][0]["image"] = "data:image/jpeg;base64,AAAA"
    assert world.analyse(session, sequence=attempt, key="k2").status_code == 422
    attempt = sequence_json(REFERENCE_ANGLES)
    attempt["frames"][0]["landmarks"][0]["thumbnail"] = "x"
    assert world.analyse(session, sequence=attempt, key="k3").status_code == 422
    assert world.count("pose_sequences") == 1  # only the reference's own sequence


def test_create_app_exposes_no_media_route(settings: Settings) -> None:
    app = create_app(settings)
    paths = " ".join(getattr(route, "path", "") for route in app.routes)
    assert not re.search(r"video|upload|media|image|record", paths, re.I)
