"""Contract model validation and schema-export drift check."""

from __future__ import annotations

import json
import math
from datetime import UTC, datetime
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.contracts import build_json_schema
from app.contracts.models import (
    Landmark,
    PauseResult,
    PauseStatus,
    PoseFrame,
    PoseSequence,
    ReviewAction,
    ReviewEvent,
    SequenceSource,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
SCHEMA_FILE = REPO_ROOT / "contracts" / "jsonschema" / "v1" / "contracts.schema.json"


def _frame(index: int, t_ms: float, detected: bool = True) -> PoseFrame:
    landmarks = [Landmark(id=11, x=0.1, y=0.2, z=0.0, visibility=0.9)] if detected else []
    return PoseFrame(frame_index=index, t_ms=t_ms, landmarks=landmarks, detected=detected)


def test_exported_schema_is_up_to_date() -> None:
    assert SCHEMA_FILE.exists(), "Run: python scripts/export_contract_schemas.py"
    committed = json.loads(SCHEMA_FILE.read_text(encoding="utf-8"))
    assert committed == build_json_schema(), "Schema drift: run python scripts/export_contract_schemas.py"


def test_sequence_preserves_undetected_frames() -> None:
    seq = PoseSequence(
        source=SequenceSource.SYNTHETIC,
        coordinate_space="WORLD_M",
        frames=[_frame(0, 0), _frame(1, 33.3, detected=False), _frame(2, 66.7)],
    )
    assert [f.detected for f in seq.frames] == [True, False, True]


def test_undetected_frame_cannot_carry_landmarks() -> None:
    with pytest.raises(ValidationError):
        PoseFrame(
            frame_index=0,
            t_ms=0,
            detected=False,
            landmarks=[Landmark(id=0, x=0, y=0, z=0, visibility=None)],
        )


@pytest.mark.parametrize(
    "frames",
    [
        [_frame(1, 0), _frame(1, 10)],  # repeated frame index
        [_frame(0, 20), _frame(1, 10)],  # time going backwards
    ],
)
def test_sequence_rejects_non_monotonic_frames(frames: list[PoseFrame]) -> None:
    with pytest.raises(ValidationError):
        PoseSequence(source=SequenceSource.SYNTHETIC, coordinate_space="WORLD_M", frames=frames)


@pytest.mark.parametrize("bad", [math.nan, math.inf, -math.inf])
def test_landmarks_reject_non_finite_numbers(bad: float) -> None:
    with pytest.raises(ValidationError):
        Landmark(id=0, x=bad, y=0, z=0, visibility=0.5)


def test_unmeasurable_pause_is_null_not_zero() -> None:
    pause = PauseResult(status=PauseStatus.UNAVAILABLE, duration_ms=None, algorithm_version="v0")
    assert pause.duration_ms is None


def test_contract_example_pause_result_validates() -> None:
    # Synthetic illustration from the shared interface contract §2.
    PauseResult.model_validate(
        {
            "status": "MEASURED",
            "duration_ms": 1500,
            "start_ms": 500,
            "end_ms": 2000,
            "reason_codes": [],
            "algorithm_version": "synthetic-example-v1",
        }
    )


def test_correction_requires_statement_id() -> None:
    with pytest.raises(ValidationError):
        ReviewEvent(
            review_id="r",
            session_id="s",
            analysis_id="a",
            reviewer_id="u",
            action=ReviewAction.DISMISS,
            created_at=datetime.now(UTC),
        )


def test_models_forbid_unknown_fields() -> None:
    with pytest.raises(ValidationError):
        Landmark.model_validate({"id": 0, "x": 0, "y": 0, "z": 0, "visibility": None, "score": 1})
