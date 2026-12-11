"""The exported JSON Schema covers every contract type named in the shared interface contract."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = json.loads((ROOT / "contracts" / "jsonschema" / "v1" / "contracts.schema.json").read_text("utf-8"))

REQUIRED_TYPES = {
    "ExerciseId",
    "Landmark",
    "PoseFrame",
    "PoseSequence",
    "Reference",
    "Session",
    "QualityResult",
    "FeatureResult",
    "PauseResult",
    "AlignmentResult",
    "FuzzyResult",
    "FeedbackStatement",
    "Analysis",
    "ReviewEvent",
    "BenchmarkRun",
}


def test_schema_defines_all_contract_types() -> None:
    assert REQUIRED_TYPES <= set(SCHEMA["$defs"])


def test_schema_is_marked_draft_until_frozen() -> None:
    assert SCHEMA["x-status"] == "DRAFT"
    assert SCHEMA["x-schema-version"] == "1.0"


def test_review_priority_has_no_clinical_vocabulary() -> None:
    values = set(SCHEMA["$defs"]["ReviewPriority"]["enum"])
    assert values == {"LOW", "MEDIUM", "HIGH"}
    text = json.dumps(SCHEMA).lower()
    for forbidden in ("diagnos", "recovery_score", "safety_score", "prescri"):
        assert forbidden not in text
