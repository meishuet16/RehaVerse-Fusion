"""P2 evaluation CLI: evaluate matched runs, publish eligible evidence, validate published folders.

Run from ``ml/``::

    python scripts/p2_evaluate.py evaluate --runs <run>/<model> [<run>/<model> ...] [--out PATH]
    python scripts/p2_evaluate.py publish  --runs ... [--docs-root ../docs/experiments] [--dry-run-dir DIR]
    python scripts/p2_evaluate.py validate [--docs-root ../docs/experiments]

``--runs`` takes model directories under the artifact root, e.g.
``artifacts/<run_id>/ridge artifacts/<run_id>/cnn1d``. Options: ``--n-boot``
(default 2000), ``--seed`` (default 3103), ``--registry`` (default
``docs/experiments/p2/permissions.json``), ``--test-summary`` (one line).

Exit codes: 0 ok, 3 not comparable / malformed, 5 publication refused
(ineligible), 7 published evidence failed validation.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

ML_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ML_ROOT))

from evaluation.analysis import LABELS, evaluate, restricted_diagnostics
from evaluation.bootstrap import DEFAULT_N_BOOT, DEFAULT_SEED
from evaluation.predictions import ComparabilityError, load_prediction_set, match_prediction_sets
from evaluation.publish import (
    PublicationError,
    build_bundle,
    eligibility,
    load_registry,
    validate_published,
    write_bundle,
)

EXIT_OK, EXIT_NOT_COMPARABLE, EXIT_REFUSED, EXIT_INVALID = 0, 3, 5, 7
DOCS_EXPERIMENTS = ML_ROOT.parent / "docs" / "experiments"
DEFAULT_REGISTRY = DOCS_EXPERIMENTS / "p2" / "permissions.json"
DEFAULT_TEST_SUMMARY = "see docs/experiments/p2/P2_BENCHMARK_REPORT.md (reproduction section)"


def _matched_and_report(args):
    sets = [load_prediction_set(Path(p)) for p in args.runs]
    task = sets[0].run_config.get("task_id")
    labels = LABELS[task][0] if task in LABELS else None
    if task == "SYNTHETIC_DEV" and sets[0].run_config.get("task_kind") == "regression":
        labels = None
    matched = match_prediction_sets(sets, labels=labels)
    return matched, evaluate(matched, args.n_boot, args.seed)


def _command(args) -> str:
    # model directories by run/model name only: no local paths in published text
    runs = " ".join(f"<artifacts>/{Path(p).parent.name}/{Path(p).name}" for p in args.runs)
    return f"python scripts/p2_evaluate.py {args.command} --runs {runs} --n-boot {args.n_boot} --seed {args.seed}"


def cmd_evaluate(args) -> int:
    try:
        matched, report = _matched_and_report(args)
    except ComparabilityError as exc:
        print(f"not comparable: {exc}", file=sys.stderr)
        return EXIT_NOT_COMPARABLE
    out = (
        Path(args.out)
        if args.out
        else ML_ROOT
        / "artifacts"
        / "evaluations"
        / f"{matched.split_id}__{datetime.now(UTC):%Y%m%dT%H%M%SZ}.json"
    )
    if out.resolve().is_relative_to(DOCS_EXPERIMENTS.parent.resolve()) or out.exists():
        print("refused: evaluation must be local and new", file=sys.stderr)
        return EXIT_REFUSED
    if out.resolve().is_relative_to((ML_ROOT / "artifacts").resolve()):
        report["restricted_local_only"] = restricted_diagnostics(matched)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")
    if matched.is_synthetic:
        print("NOTE: synthetic development runs; numbers below are not results", file=sys.stderr)
    print(f"{matched.task_id} split={matched.split_id} models={matched.models}")
    print(f"coverage: {report['coverage']}")
    for line in report["findings"]:
        print(f"- {line}")
    print(f"local evaluation written to {out} (do not commit)")
    return EXIT_OK


def cmd_publish(args) -> int:
    try:
        matched, report = _matched_and_report(args)
        reasons = eligibility(matched, load_registry(Path(args.registry)))
    except (ComparabilityError, PublicationError) as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return EXIT_NOT_COMPARABLE if isinstance(exc, ComparabilityError) else EXIT_REFUSED
    dry = Path(args.dry_run_dir).resolve() if args.dry_run_dir else None
    if dry is not None and dry.is_relative_to(DOCS_EXPERIMENTS.parent.resolve()):
        print("refused: --dry-run-dir must be outside docs/", file=sys.stderr)
        return EXIT_REFUSED
    # a synthetic dry run is exempt only from the synthetic flag and its placeholder permission id
    exempt = ("synthetic development data", "'synthetic-dev'")
    blocking = reasons if dry is None else [r for r in reasons if not any(e in r for e in exempt)]
    if dry is not None and not matched.is_synthetic:
        blocking = reasons  # dry runs are for synthetic demonstrations only
    if blocking:
        print("publication refused (nothing written):", file=sys.stderr)
        for reason in blocking:
            print(f"  - {reason}", file=sys.stderr)
        return EXIT_REFUSED
    try:
        bundles = build_bundle(matched, report, _command(args), args.test_summary)
        written = write_bundle(bundles, dry or Path(args.docs_root))
    except PublicationError as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return EXIT_REFUSED
    label = "dry run (synthetic, not evidence)" if dry else "published"
    for path in written:
        print(f"{label}: {path.name}")
    return EXIT_OK


def cmd_validate(args) -> int:
    results = validate_published(Path(args.docs_root))
    if not results:
        print("no published runs found (no manifest.json folders)")
        return EXIT_OK
    bad = {k: v for k, v in results.items() if v}
    for folder, errors in results.items():
        print(f"{folder}: {'OK' if not errors else 'INVALID'}")
        for error in errors:
            print(f"  - {error}")
    return EXIT_INVALID if bad else EXIT_OK


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="p2_evaluate", description="P2 held-out evaluation and evidence")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("evaluate", "publish"):
        p = sub.add_parser(name)
        p.add_argument("--runs", nargs="+", required=True, help="model directories of runs to compare")
        p.add_argument("--n-boot", type=int, default=DEFAULT_N_BOOT)
        p.add_argument("--seed", type=int, default=DEFAULT_SEED)
    sub.choices["evaluate"].add_argument(
        "--out", help="local evaluation JSON (default ml/artifacts/evaluations/)"
    )
    pub = sub.choices["publish"]
    pub.add_argument("--docs-root", default=str(DOCS_EXPERIMENTS))
    pub.add_argument("--registry", default=str(DEFAULT_REGISTRY))
    pub.add_argument("--dry-run-dir", help="write a synthetic dry-run bundle here (outside docs/)")
    pub.add_argument("--test-summary", default=DEFAULT_TEST_SUMMARY)
    val = sub.add_parser("validate")
    val.add_argument("--docs-root", default=str(DOCS_EXPERIMENTS))
    return parser


COMMANDS = {"evaluate": cmd_evaluate, "publish": cmd_publish, "validate": cmd_validate}


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return COMMANDS[args.command](args)


if __name__ == "__main__":
    raise SystemExit(main())
