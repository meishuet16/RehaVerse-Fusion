"""Publication tests: eligibility, privacy scan, integrity validation (synthetic fixtures only)."""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import pytest
from test_eval_predictions import CONFIG, _rows, write_set

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import p2_evaluate as cli

from evaluation.analysis import evaluate
from evaluation.predictions import load_prediction_set, match_prediction_sets
from evaluation.publish import PublicationError, build_bundle, eligibility, validate_published, write_bundle

CODE = {"commit": "abc123", "dirty": False, "ml_source_sha256": "s" * 64}


def _fixture(tmp_path, synthetic=False, permission="PERM-1"):
    config = {
        **CONFIG,
        "task_id": "UIPRMD_M07_BINARY",
        "dataset": "UIPRMD",
        "is_synthetic": synthetic,
        "code": CODE,
    }
    n = 20
    subjects = [f"uiprmd-{i // 2:012d}" for i in range(n)]
    folds = [f"fold{(i // 2) % 5}" for i in range(n)]
    dirs = []
    for model, preds in (("majority_class", [0] * n), ("logreg", [i % 2 for i in range(n)])):
        rows = _rows(model, preds, folds=folds, subjects=subjects)
        d = write_set(tmp_path / "art", "run1", model, rows, config=config)
        manifest = json.loads((d / "manifest.json").read_text())
        manifest.update(
            {
                "task_id": "UIPRMD_M07_BINARY",
                "dataset": "UIPRMD",
                "dataset_version": "test-fixture",
                "permission_id": permission,
                "split_id": "syn_v1",
                "commit": "abc123",
                "seed": 0,
                "is_synthetic": synthetic,
            }
        )
        (d / "manifest.json").write_text(json.dumps(manifest))
        dirs.append(d)
    return dirs


def _registry(tmp_path, records):
    path = tmp_path / "permissions.json"
    path.write_text(json.dumps({"records": records}))
    return path


GRANTED = [{"permission_id": "PERM-1", "dataset": "UIPRMD", "status": "GRANTED"}]


def _matched(dirs):
    return match_prediction_sets([load_prediction_set(d) for d in dirs], labels=(0, 1))


def test_eligibility_requires_granted_permission_and_real_data(tmp_path):
    matched = _matched(_fixture(tmp_path))
    assert eligibility(matched, {}) != []
    assert eligibility(matched, {r["permission_id"]: r for r in GRANTED}) == []
    pending = [{"permission_id": "PERM-1", "dataset": "UIPRMD", "status": "PENDING"}]
    assert eligibility(matched, {r["permission_id"]: r for r in pending})
    syn = _matched(_fixture(tmp_path / "s", synthetic=True))
    assert any("synthetic" in r for r in eligibility(syn, {r["permission_id"]: r for r in GRANTED}))


def test_bundle_is_valid_aggregate_only_and_validates(tmp_path):
    matched = _matched(_fixture(tmp_path))
    report = evaluate(matched, n_boot=200)
    bundles = build_bundle(matched, report, "python scripts/p2_evaluate.py publish", "unit test")
    docs = tmp_path / "docs"
    written = write_bundle(bundles, docs)
    assert sorted(p.name for p in written) == ["run1__logreg", "run1__majority_class"]
    assert validate_published(docs) == {"run1__logreg": [], "run1__majority_class": []}
    text = "".join(p.read_text() for p in (docs / "run1__logreg").iterdir())
    assert "uiprmd-000000000001" not in text and "r1," not in text
    manifest = json.loads((docs / "run1__logreg" / "manifest.json").read_text())
    assert manifest["metrics"]["confusion_11"] == 10
    assert manifest["status"] == "COMPLETED" and manifest["metrics"]["macro_f1"] == pytest.approx(1.0)
    # republishing identical content is a no-op; changed content is refused
    assert write_bundle(bundles, docs) == []
    (docs / "run1__logreg" / "limitations.md").write_text("edited")
    with pytest.raises(PublicationError, match="different content"):
        write_bundle(bundles, docs)


def test_privacy_scan_blocks_identifiers_and_paths(tmp_path):
    matched = _matched(_fixture(tmp_path))
    report = evaluate(matched, n_boot=200)
    report["findings"].append("worst subject uiprmd-000000000003")
    with pytest.raises(PublicationError, match="subject key"):
        build_bundle(matched, report, "cmd", "t")
    report["findings"][-1] = "see C:\\Users\\someone\\data"
    with pytest.raises(PublicationError, match="absolute path"):
        build_bundle(matched, report, "cmd", "t")


def test_validator_fails_closed_on_tampering(tmp_path):
    matched = _matched(_fixture(tmp_path))
    docs = tmp_path / "docs"
    write_bundle(build_bundle(matched, evaluate(matched, n_boot=200), "cmd", "t"), docs)
    folder = docs / "run1__logreg"
    with (folder / "metrics.csv").open("a", newline="") as handle:
        csv.writer(handle).writerow(["macro_f1_extra", "0.5", 200, 1])
    (docs / "run1__majority_class" / "evidence.json").write_text("{broken")
    results = validate_published(docs)
    assert any("does not match" in e for e in results["run1__logreg"])
    assert any("malformed JSON" in e for e in results["run1__majority_class"])
    m = json.loads((folder / "manifest.json").read_text())
    m["status"] = "RUNNING"
    (folder / "manifest.json").write_text(json.dumps(m))
    assert any("invalid manifest" in e or "COMPLETED" in e for e in validate_published(docs)["run1__logreg"])


def test_cli_refuses_blocked_and_synthetic_publication(tmp_path, capsys):
    real = _fixture(tmp_path / "real")
    docs = tmp_path / "docs"
    args = ["publish", "--runs", *map(str, real), "--docs-root", str(docs), "--n-boot", "200"]
    assert cli.main([*args, "--registry", str(_registry(tmp_path, []))]) == cli.EXIT_REFUSED
    assert not docs.exists()
    assert "not GRANTED" in capsys.readouterr().err
    assert cli.main([*args, "--registry", str(_registry(tmp_path, GRANTED))]) == cli.EXIT_OK
    assert cli.main(["validate", "--docs-root", str(docs)]) == cli.EXIT_OK

    syn = _fixture(tmp_path / "syn", synthetic=True)
    sargs = ["publish", "--runs", *map(str, syn), "--docs-root", str(docs), "--n-boot", "200"]
    reg = str(_registry(tmp_path, GRANTED))
    assert cli.main([*sargs, "--registry", reg]) == cli.EXIT_REFUSED
    dry = tmp_path / "dry"
    assert cli.main([*sargs, "--registry", reg, "--dry-run-dir", str(dry)]) == cli.EXIT_OK
    assert json.loads((dry / "run1__logreg" / "manifest.json").read_text())["is_synthetic"] is True
    inside_docs = cli.DOCS_EXPERIMENTS / "should_not_exist"
    assert cli.main([*sargs, "--registry", reg, "--dry-run-dir", str(inside_docs)]) == cli.EXIT_REFUSED
    assert not inside_docs.exists()


def test_cli_evaluate_rejects_mismatched_runs(tmp_path):
    a = _fixture(tmp_path / "a")
    other = write_set(
        tmp_path / "b", "run2", "cnn1d", _rows("cnn1d", [0] * 6), config={**CONFIG, "code": CODE}
    )
    assert (
        cli.main(["evaluate", "--runs", str(a[0]), str(other), "--n-boot", "200"]) == cli.EXIT_NOT_COMPARABLE
    )


def test_repository_registry_is_empty_and_docs_validate():
    registry = json.loads((cli.DEFAULT_REGISTRY).read_text())
    assert registry["records"] == []
    assert all(not errors for errors in validate_published(cli.DOCS_EXPERIMENTS).values())


def test_local_diagnostics_never_copied_to_publication(tmp_path):
    from evaluation.analysis import restricted_diagnostics

    matched = _matched(_fixture(tmp_path))
    report = evaluate(matched, n_boot=100)
    report["restricted_local_only"] = restricted_diagnostics(matched)
    assert len(report["restricted_local_only"]["logreg"]["per_subject"]) == 10
    bundle = build_bundle(matched, report, "cmd", "test")
    assert "per_subject" not in json.dumps(bundle)
    with pytest.raises(PublicationError):
        write_bundle({"../outside": next(iter(bundle.values()))}, tmp_path)


def test_narrow_permission_and_duplicate_fields(tmp_path):
    from evaluation.publish import load_registry

    matched = _matched(_fixture(tmp_path))
    grant = {
        **GRANTED[0],
        "dataset_fingerprint": matched.dataset_fingerprint,
        "split_hash": matched.split_hash,
        "commit": "abc123",
        "run_ids": [s.run_id for s in matched.sets.values()],
    }
    assert eligibility(matched, {"PERM-1": grant}) == []
    for key, invalid in (
        ("split_hash", "wrong"),
        ("commit", "deadbee"),
        ("run_ids", []),
        ("dataset_fingerprint", "wrong"),
    ):
        assert eligibility(matched, {"PERM-1": {**grant, key: invalid}})
    path = tmp_path / "bad.json"
    path.write_text('{"records":[],"records":[]}')
    with pytest.raises(PublicationError):
        load_registry(path)
