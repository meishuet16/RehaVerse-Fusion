"""Render the reviewed local D evaluation without releasing participant diagnostics."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.data_workspace import sha256_file
from training.run_common import DEFAULT_ARTIFACTS

EXPECTED = "37603beabec68121fac4fe23e711148887ebdd395a0c4f6338f4cfd4e0bca565"


def ci(value):
    return f"{value['estimate']:.4f} [{value['lower']:.4f}, {value['upper']:.4f}]"


def render(d):
    lines = [
        "# Phase D · UI-PRMD m07 · private evaluation",
        "",
        f"Evaluation SHA-256 `{EXPECTED}`",
        f"Dataset `{d['dataset_fingerprint']}`",
        f"Split `{d['split_hash']}`",
        "",
        "Each of ten participants supplied ten correct and ten suboptimal episodes. All 200 episodes",
        "have held-out predictions from each model. Intervals use 2,000 paired participant draws, seed 3103.",
        "Rows are actual classes, columns predicted classes. Both use correct then suboptimal.",
        "",
        "| Model | Accuracy (95% CI) | Macro-F1 (95% CI) | Matrix |",
        "|---|---|---|---|",
    ]
    for name, m in d["models"].items():
        lines.append(
            f"| {name} | {ci(m['accuracy'])} | {ci(m['macro_f1'])} | {m['confusion_matrix']['counts']} |"
        )
    lines += ["", "| Model | Class | Precision | Recall (95% CI) | F1 |", "|---|---|---|---|---|"]
    for name, m in d["models"].items():
        for label, i in d["label_order"].items():
            row = m["per_class"][label]
            lines.append(
                f"| {name} | {i} | {row['precision']:.4f} | {ci(m['recall'][i])} | {row['f1']:.4f} |"
            )
    lines += ["", "## Paired Macro-F1 differences", ""]
    for key, value in d["paired_macro_f1_differences"].items():
        lines.append(f"- {key} {ci(value)}")
    lines += [
        "",
        "## Variation and errors",
        "",
        "| Model | Fold Macro-F1 in order | Participant range |",
        "|---|---|---|",
    ]
    for name, m in d["models"].items():
        f = ", ".join(f"{v['macro_f1']:.4f}" for v in m["per_fold"].values())
        scores = [v["macro_f1"] for v in d["restricted_local_only"][name]["per_subject"].values()]
        lines.append(f"| {name} | {f} | {min(scores):.4f}–{max(scores):.4f} |")
    overlap = d["error_analysis"]["shared_errors"]
    models = d["models"]
    best = max(models, key=lambda n: models[n]["macro_f1"]["estimate"])
    lines.extend(
        [
            "",
            f"Highest observed pooled Macro-F1: {best}.",
            f"Shared errors across learned models: {overlap['both_learned']}.",
            f"CNN alone versus logistic regression: {overlap['cnn_only_vs_logreg']}.",
            f"Logistic regression alone versus CNN: {overlap['logreg_only_vs_cnn']}.",
            f"All three wrong: {overlap['all']}.",
            "",
        ]
    )
    for pair, value in d["paired_macro_f1_differences"].items():
        direction = "includes zero" if value["lower"] <= 0 <= value["upper"] else "excludes zero"
        lines.append(f"- {pair} interval {direction}.")
    for name, m in models.items():
        (_, fp), (fn, _) = m["confusion_matrix"]["counts"]
        lowest = min(m["per_fold"], key=lambda k: m["per_fold"][k]["macro_f1"])
        lines.append(f"- {name} produced {fp} false flags and {fn} misses. Minimum fold F1 at {lowest}.")
    lines += [
        "",
        "Only two participants contribute to each fold. Each interval conditions on fixed predictions.",
        "The ten healthy participants performed scripted movements. Variation in duration, segmentation",
        "or recording conditions may affect results. These data cannot establish error subtype, clinical",
        "benefit or performance on patients. No model was retuned after inspecting held-out predictions.",
    ]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    source = DEFAULT_ARTIFACTS / "D-m07-evaluation-v1.json"
    if sha256_file(source) != EXPECTED:
        raise ValueError("unreviewed evaluation")
    text = render(json.loads(source.read_text(encoding="utf-8")))
    out = source.with_suffix(".report.md")
    if out.exists():
        if out.read_text(encoding="utf-8") != text:
            raise ValueError("report changed")
    else:
        with out.open("x", encoding="utf-8") as f:
            f.write(text)
    print(sha256_file(out))
