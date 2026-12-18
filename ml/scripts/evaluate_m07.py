"""Read-only evaluation of the original sealed Phase C runs. Local outputs only."""

import json
import sys
from pathlib import Path

import numpy as np
from sklearn.metrics import confusion_matrix, f1_score

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.data_workspace import sha256_file
from evaluation.analysis import evaluate, restricted_diagnostics
from evaluation.bootstrap import cluster_draws, interval
from evaluation.classification import macro_f1, per_class
from evaluation.predictions import load_prediction_set, match_prediction_sets
from scripts.freeze_m07 import DOCUMENT
from training.run_common import DEFAULT_ARTIFACTS

SEAL = "0c12c71b0c6db4cf909fe833da66ee17eeae32abe4a15396f80181728c6a643f"
COMMIT = "e53b9390687bd3defadbc6882e8b3505e72ad3f7"
SOURCE = "44d284edcf8cb5f9ce4c0221a1abb7645011192ae1155ab383964aec7d0bb009"
CONFIGS = {
    "C-m07-base-v1": "5e3c8ad6c7a91bca761d303d93ad960480a0f78dcc5865cbce8777c8ad3f95de",
    "C-m07-cnn-v1": "837074949c51f2ce61f2856c09d069871445d23db7923dc9c0d664ef7b48cbad",
}
LABELS = (0, 1)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def verify_files(root, files):
    for name, digest in files.items():
        path = root / name
        if (
            not path.resolve().is_relative_to(root.resolve())
            or not path.is_file()
            or sha256_file(path) != digest
        ):
            raise ValueError("sealed artifact mismatch")


def load_sealed(root):
    path = root / "C-m07-cnn-v1-verification.json"
    if sha256_file(path) != SEAL:
        raise ValueError("verification report mismatch")
    seal = read(path)
    verify_files(root, seal["files"])
    for name, digest in CONFIGS.items():
        config = root / name / "run_config.json"
        if sha256_file(config) != digest or read(config)["code"] != {
            "commit": COMMIT,
            "dirty": False,
            "ml_source_sha256": SOURCE,
        }:
            raise ValueError("training identity or configuration drift")
    base, cnn = (root / name for name in CONFIGS)
    paths = (base / "majority_class", base / "logreg", cnn / "cnn1d")
    matched = match_prediction_sets([load_prediction_set(p) for p in paths], LABELS, "UIPRMD_M07_BINARY")
    spec = read(Path(__file__).resolve().parents[2] / DOCUMENT)["UIPRMD_M07_BINARY"]
    if (
        matched.is_synthetic
        or len(matched.keys) != spec["recordings"]
        or len(set(matched.subjects)) != spec["subjects"]
        or not matched.dataset_fingerprint == seal["dataset_fingerprint"] == spec["dataset_fingerprint"]
        or not matched.split_hash == seal["split_hash"] == spec["split_hash"]
    ):
        raise ValueError("population drift")
    return matched


def analyse(matched, n_boot=2000, seed=3103):
    report = evaluate(matched, n_boot, seed)
    draws = cluster_draws(matched.subjects, n_boot, seed)
    y = matched.y_true
    errors = {}
    for name, p in matched.predictions.items():
        model = report["models"][name]
        if confusion_matrix(y, p, labels=LABELS).tolist() != model["confusion_matrix"][
            "counts"
        ] or not np.isclose(
            f1_score(y, p, average="macro", labels=LABELS, zero_division=0), model["macro_f1"]["estimate"]
        ):
            raise ValueError("independent metric check failed")
        model["accuracy"] = interval(lambda i, p=p: np.mean(y[i] == p[i]), len(y), draws)
        model["per_class"] = per_class(y, p, LABELS)
        errors[name] = p != y
        for fold, row in model["per_fold"].items():
            mask = matched.folds == fold
            row["accuracy"] = None if row["suppressed"] else float(np.mean(y[mask] == p[mask]))
    a, b = matched.predictions["cnn1d"], matched.predictions["logreg"]
    report["paired_macro_f1_differences"]["cnn1d - logreg"] = interval(
        lambda i: (
            macro_f1(y[i], a[i], LABELS) - macro_f1(y[i], b[i], LABELS)
            if len(np.unique(y[i])) == 2
            else np.nan
        ),
        len(y),
        draws,
    )
    report["error_analysis"]["shared_errors"] = {
        "all": int(np.logical_and.reduce(list(errors.values())).sum()),
        "both_learned": int(np.sum((a != y) & (b != y))),
        "cnn_only_vs_logreg": int(np.sum((a != y) & (b == y))),
        "logreg_only_vs_cnn": int(np.sum((b != y) & (a == y))),
    }
    report["restricted_local_only"] = restricted_diagnostics(matched)
    return report


def main():
    report = analyse(load_sealed(DEFAULT_ARTIFACTS))
    report["provenance"] = {
        "seal": SEAL,
        "commit": COMMIT,
        "source": SOURCE,
        "configs": CONFIGS,
        "evaluation_script": sha256_file(Path(__file__)),
    }
    payload = json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n"
    target = DEFAULT_ARTIFACTS / "D-m07-evaluation-v1.json"
    if target.exists():
        if target.read_text(encoding="utf-8") != payload:
            raise ValueError("evaluation changed, original retained")
    else:
        with target.open("x", encoding="utf-8", newline="\n") as f:
            f.write(payload)
    print("Local evaluation verified", sha256_file(target))


if __name__ == "__main__":
    main()
