"""Replay local Phase C evidence. Never print participant keys or predictions."""

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.data_workspace import sha256_file
from evaluation.classification import confusion, macro_f1, per_class
from evaluation.predictions import load_prediction_set, match_prediction_sets
from features.movement import feature_matrix, schema_for
from models.cnn import CNNConfig, TemporalCNN
from preprocessing.transforms import ChannelScaler, PreprocessConfig
from scripts.freeze_m07 import DOCUMENT, PERMISSION
from training.cnn_trainer import load_checkpoint
from training.run_baselines import _fit_predict
from training.run_common import DEFAULT_ARTIFACTS, load_inputs
from training.sequence_data import resample_all, scale_sequences


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def check_population(matched, records, split):
    folds = {key: f for f, s in split["folds"].items() for key in s["test_recordings"]}
    expected = {key: (subject, folds[key], label) for key, subject, label in records}
    actual = dict(
        zip(matched.keys, zip(matched.subjects, matched.folds, matched.y_true, strict=True), strict=True)
    )
    require(actual == expected and len(matched.keys) == len(records), "population or target drift")


def replay(base, cnn):
    inputs = load_inputs("uiprmd", None, None, None, PERMISSION)
    require(not isinstance(inputs, int), "training inputs unavailable")
    split = inputs.manifest
    spec = read(Path(__file__).resolve().parents[2] / DOCUMENT)["UIPRMD_M07_BINARY"]
    paths = [base / "majority_class", base / "logreg", cnn / "cnn1d"]
    matched = match_prediction_sets([load_prediction_set(p) for p in paths], (0, 1), "UIPRMD_M07_BINARY")
    require(
        not matched.is_synthetic
        and matched.split_hash == split["split_hash"] == spec["split_hash"]
        and matched.dataset_fingerprint == inputs.result.fingerprint == spec["dataset_fingerprint"],
        "snapshot drift",
    )
    check_population(matched, inputs.records, split)
    report = {
        "dataset_fingerprint": matched.dataset_fingerprint,
        "split_hash": matched.split_hash,
        "config_sha256": {},
        "folds": {},
    }
    for path in paths:
        run = matched.sets[path.name]
        require(
            read(path.parent / "split.json") == split
            and run.manifest["permission_id"] == PERMISSION
            and run.manifest["commit"] == run.run_config["code"]["commit"]
            and not run.run_config["code"]["dirty"]
            and run.manifest["seed"] == 3103
            and run.manifest["predictions"] == len(matched.keys),
            "run metadata drift",
        )
        report["config_sha256"][path.name] = sha256_file(path.parent / "run_config.json")
    recs = inputs.result.accepted
    keys = [r.recording_key for r in recs]
    groups = np.asarray([r.subject_key for r in recs])
    y = np.asarray([r.label for r in recs])
    x = feature_matrix(recs, schema_for("UIPRMD"))
    prep = PreprocessConfig(expected_channels=66)
    seq, _ = resample_all(recs, prep)
    require(np.array_equal(seq, resample_all(recs, prep)[0]), "resampling not repeatable")
    model = TemporalCNN(CNNConfig(66, "binary")).eval()
    for fold, part in split["folds"].items():
        test = np.isin(keys, part["test_recordings"])
        inner = ~test & ~np.isin(groups, part["validation_subjects"])
        idx = [matched.keys.index(k) for k in np.asarray(keys)[test]]
        result = {}
        for name in ("majority_class", "logreg"):
            pred, _ = _fit_predict(
                name, x[~test], y[~test], groups[~test], x[test], 3103, part["validation_subjects"]
            )
            require(np.array_equal(pred, matched.predictions[name][idx]), "baseline replay mismatch")
        folder = cnn / "cnn1d" / fold
        info = read(folder / "fold_result.json")
        history = read(folder / "history.json")["history"]
        checkpoint = load_checkpoint(folder / "best.pt", cnn)
        require(
            len(history) == info["epochs_run"]
            and checkpoint["epoch"] == info["best_epoch"]
            and history[info["best_epoch"] - 1]["val_metric"] == info["best_val_metric"],
            "history mismatch",
        )
        model.load_state_dict(checkpoint["state_dict"])
        scaler = ChannelScaler().fit(list(seq[inner]))
        require(scaler.to_dict() == read(folder / "prep_state.json")["channel_scaler"], "scaler drift")
        batch = np.ascontiguousarray(scale_sequences(seq[test], scaler).transpose(0, 2, 1), dtype=np.float32)
        with torch.no_grad():
            logits = model(torch.from_numpy(batch)).numpy()
        with (folder / "predictions.csv").open(encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        require(
            [r["recording_key"] for r in rows] == list(np.asarray(keys)[test])
            and np.allclose(logits, [float(r["logit"]) for r in rows], rtol=1e-5, atol=1e-6)
            and np.array_equal(logits > 0, matched.predictions["cnn1d"][idx]),
            "checkpoint replay mismatch",
        )
        for name, predictions in matched.predictions.items():
            p = predictions[idx]
            result[name] = {
                "accuracy": float(np.mean(y[test] == p)),
                "macro_f1": macro_f1(y[test], p, (0, 1)),
                "classes": per_class(y[test], p, (0, 1)),
                "confusion": confusion(y[test], p, (0, 1)),
            }
        report["folds"][fold] = result
    report["files"] = {
        str(p.relative_to(DEFAULT_ARTIFACTS).as_posix()): sha256_file(p)
        for root in (base, cnn)
        for p in sorted(root.rglob("*"))
        if p.is_file()
    }
    return json.dumps(report, sort_keys=True, indent=2, allow_nan=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("base")
    parser.add_argument("cnn")
    args = parser.parse_args()
    base, cnn = (DEFAULT_ARTIFACTS / name for name in (args.base, args.cnn))
    output = DEFAULT_ARTIFACTS / f"{cnn.name}-verification.json"
    report = replay(base, cnn)
    if output.exists():
        require(output.read_text(encoding="utf-8") == report, "sealed report changed")
    else:
        with output.open("x", encoding="utf-8") as f:
            f.write(report)
    print("Verified three models, five folds and all held-out rows.", sha256_file(output))
