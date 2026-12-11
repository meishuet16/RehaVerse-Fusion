"""Build the combined JSON Schema document for all contract models."""

from __future__ import annotations

from typing import Any

from pydantic.json_schema import models_json_schema

from app.contracts.models import ALL_CONTRACT_MODELS, SCHEMA_VERSION


def build_json_schema() -> dict[str, Any]:
    _, definitions = models_json_schema(
        [(model, "validation") for model in ALL_CONTRACT_MODELS],
        ref_template="#/$defs/{model}",
    )
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": "https://rehaverse-fusion.local/contracts/v1/contracts.schema.json",
        "title": "RehaVerse Fusion shared data contract",
        "description": (
            "DRAFT — generated from backend/app/contracts/models.py. Do not edit by hand. "
            "Not frozen until approved at the interface freeze."
        ),
        "x-schema-version": SCHEMA_VERSION,
        "x-status": "DRAFT",
        "$defs": definitions.get("$defs", {}),
    }
