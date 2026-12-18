"""Synthetic checks for raw-export readiness and held-out evidence."""

import json
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from datasets import synthetic, uiprmd
from datasets.base import DatasetUnavailableError
from datasets.registry import get_task, load_and_validate, load_config
from features.movement import extract, schema_for
from scripts.freeze_m07 import DOCUMENT


def test_frozen_spec_matches_registry():
    spec = json.loads((Path(__file__).resolve().parents[2] / DOCUMENT).read_text(encoding="utf-8"))
    m = spec["UIPRMD_M07_BINARY"]
    assert m["dataset_fingerprint"] == uiprmd.RAW_FINGERPRINT
    assert m["version"] == uiprmd.AUDIT_VERSION
    assert m["labels"] == list(uiprmd.LABELS.values())
    assert m["split_id"] == load_config()["uiprmd"]["split"]["split_id"]


def test_release_folder_name_cannot_promote_other_content(tmp_path):
    root = tmp_path / "raw" / "uiprmd" / uiprmd.AUDIT_VERSION
    synthetic.write_uiprmd_tree(root, subjects=2, episodes=2, frames=12)
    (root / "SYNTHETIC").unlink()
    with pytest.raises(DatasetUnavailableError, match="ACCESS_PENDING"):
        load_and_validate(get_task("uiprmd", load_config()), tmp_path)


def test_export_features_ignore_identity_condition_and_paths(tmp_path):
    synthetic.write_uiprmd_tree(tmp_path / "raw" / "uiprmd", subjects=2, episodes=2, frames=12)
    r = uiprmd.UIPRMDAdapter().load(tmp_path).recordings[0]
    schema = schema_for("UIPRMD")
    vector = extract(r, schema)
    assert len(vector) == 331 and schema.units == "source units"
    assert vector[-1] == pytest.approx(11 / 30)
    other = replace(r, recording_key="changed", subject_key="other", label=1 - r.label, source_path="other")
    np.testing.assert_array_equal(vector, extract(other, schema))


@pytest.mark.parametrize(
    "field,value", [("keys", []), ("subjects", ["b"]), ("folds", ["fold1"]), ("y_true", [1])]
)
def test_cross_model_agreement_cannot_hide_drift(field, value):
    pytest.importorskip("torch")
    from scripts.check_m07_run import check_population

    matched = SimpleNamespace(keys=["k"], subjects=["a"], folds=["fold0"], y_true=[0])
    split = {"folds": {"fold0": {"test_recordings": ["k"]}}}
    check_population(matched, [("k", "a", 0)], split)
    setattr(matched, field, value)
    with pytest.raises(ValueError):
        check_population(matched, [("k", "a", 0)], split)
