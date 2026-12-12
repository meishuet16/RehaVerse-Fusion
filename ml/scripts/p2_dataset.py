"""P2 dataset CLI: validate, inventory and publish sanitized summaries.

Run from ``ml/``::

    python scripts/p2_dataset.py validate --dataset uiprmd
    python scripts/p2_dataset.py inventory --dataset uiprmd [--out PATH]
    python scripts/p2_dataset.py publish-summary --dataset uiprmd --out PATH
    python scripts/p2_dataset.py make-folds --dataset uiprmd [--out PATH] [--summary-out PATH]
    python scripts/p2_dataset.py check-folds --dataset uiprmd --manifest PATH
    python scripts/p2_dataset.py validate --dataset synthetic   # development only

Common options: ``--data-root`` (else REHAVERSE_ML_DATA_ROOT, else ml/data),
``--config`` (default configs/datasets_v2.json), ``--seed`` (overrides the
configured split seed; a different seed needs a new split_id).

Exit codes: 0 ok, 2 dataset unavailable / access pending, 3 no eligible
recordings, 4 split validation failed, 5 publication refused.
Messages never print recording keys, subject ids, paths inside the dataset or
target values.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from common.data_workspace import data_root
from common.splits import build_split_manifest, split_summary, validate_split_manifest
from datasets.base import DatasetUnavailableError
from datasets.inventory import local_inventory, sanitized_summary
from datasets.registry import DATASET_NAMES, ML_ROOT, get_task, load_and_validate, load_config

EXIT_OK, EXIT_UNAVAILABLE, EXIT_NO_ELIGIBLE, EXIT_SPLIT_INVALID, EXIT_REFUSED = 0, 2, 3, 4, 5
REPO_DOCS = ML_ROOT.parent / "docs"


def _write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _validated(args):
    config = load_config(Path(args.config) if args.config else None)
    task = get_task(args.dataset, config)
    root = data_root(args.data_root)
    try:
        result = load_and_validate(task, root)
    except DatasetUnavailableError as exc:
        print(f"unavailable: {exc}", file=sys.stderr)
        return task, root, None, EXIT_UNAVAILABLE
    if result.is_synthetic:
        print("NOTE: synthetic development data; not an actual dataset inventory", file=sys.stderr)
    code = EXIT_OK if result.accepted else EXIT_NO_ELIGIBLE
    return task, root, result, code


def _print_counts(result) -> None:
    print(
        f"{result.spec.dataset}: candidates={result.n_candidates} eligible_recordings={len(result.accepted)} "
        f"eligible_subjects={len({r.subject_key for r in result.accepted})} "
        f"excluded={len(result.exclusions)} ignored_files={result.ignored_files}"
    )
    for reason, count in result.counts_by_reason().items():
        print(f"  excluded {reason}: {count}")
    print(f"  fingerprint {result.fingerprint}")


def cmd_validate(args) -> int:
    _, _, result, code = _validated(args)
    if result is not None:
        _print_counts(result)
    return code


def cmd_inventory(args) -> int:
    _, root, result, code = _validated(args)
    if result is None:
        return code
    out = Path(args.out) if args.out else root / "inventory" / f"{args.dataset}.recordings.json"
    _write_json(out, local_inventory(result))
    _print_counts(result)
    print(f"local inventory written to {out} (do not commit)")
    return code


def cmd_publish_summary(args) -> int:
    _, _, result, code = _validated(args)
    if result is None:
        return code
    out = Path(args.out).resolve()
    if result.is_synthetic and out.is_relative_to(REPO_DOCS.resolve()):
        print("refused: synthetic summaries must not be published under docs/", file=sys.stderr)
        return EXIT_REFUSED
    _write_json(out, sanitized_summary(result))
    print(f"sanitized summary written to {out}")
    return code


def _records(result) -> list[tuple[str, str, object]]:
    return [(r.recording_key, r.subject_key, r.label) for r in result.accepted]


def _split_settings(task, args) -> tuple[str, int, int]:
    split = task.settings["split"]
    return (
        split["split_id"],
        int(split["n_folds"]),
        args.seed if args.seed is not None else int(split["seed"]),
    )


def _required_classes(task) -> set | None:
    mapping = task.spec.label_mapping
    return set(mapping) if mapping else None


def cmd_make_folds(args) -> int:
    task, root, result, code = _validated(args)
    if result is None or code != EXIT_OK:
        return code
    split_id, n_folds, seed = _split_settings(task, args)
    if args.seed is not None and seed != int(task.settings["split"]["seed"]):
        split_id = f"{split_id}_seed{seed}"
    records = _records(result)
    try:
        manifest = build_split_manifest(
            records,
            split_id=split_id,
            dataset=result.spec.dataset,
            dataset_fingerprint=result.fingerprint,
            n_folds=n_folds,
            seed=seed,
        )
        validate_split_manifest(
            manifest,
            records,
            dataset_fingerprint=result.fingerprint,
            expected_folds=n_folds,
            required_classes=_required_classes(task),
        )
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        print(f"split invalid: {exc}", file=sys.stderr)
        return EXIT_SPLIT_INVALID
    out = Path(args.out) if args.out else root / "splits" / f"{split_id}.json"
    if out.exists():
        existing = json.loads(out.read_text(encoding="utf-8"))
        if existing != manifest:
            print(
                f"refused: frozen split {split_id} already exists with different contents; "
                "data or settings changed, so create a new split_id and rerun all models",
                file=sys.stderr,
            )
            return EXIT_SPLIT_INVALID
        print(f"frozen split {split_id} unchanged")
    else:
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("x", encoding="utf-8") as handle:
            json.dump(manifest, handle, sort_keys=True, indent=2)
        print(f"split manifest written to {out} (local only; lists recording keys)")
    summary = split_summary(manifest, records)
    if args.summary_out:
        summary_out = Path(args.summary_out).resolve()
        if result.is_synthetic and summary_out.is_relative_to(REPO_DOCS.resolve()):
            print("refused: synthetic split summaries must not be published under docs/", file=sys.stderr)
            return EXIT_REFUSED
        _write_json(summary_out, summary)
    print(f"{split_id}: seed={seed} folds={n_folds} split_hash={manifest['split_hash']}")
    for fold, counts in summary["folds"].items():
        print(f"  {fold}: {counts}")
    return EXIT_OK


def cmd_check_folds(args) -> int:
    task, _, result, code = _validated(args)
    if result is None or code != EXIT_OK:
        return code
    try:
        manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
        settings = dict(task.settings["split"])
        if args.seed is not None and args.seed != settings["seed"]:
            settings.update(seed=args.seed, split_id=f"{settings['split_id']}_seed{args.seed}")
        validate_split_manifest(
            manifest,
            _records(result),
            expected_settings=settings,
            expected_dataset=result.spec.dataset,
            dataset_fingerprint=result.fingerprint,
            expected_folds=int(task.settings["split"]["n_folds"]),
            required_classes=_required_classes(task),
        )
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        print(f"split invalid: {exc}", file=sys.stderr)
        return EXIT_SPLIT_INVALID
    print(f"{manifest['split_id']}: valid, split_hash={manifest['split_hash']}")
    return EXIT_OK


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="p2_dataset", description="P2 dataset validation and inventory CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    def common(p: argparse.ArgumentParser, out_required: bool = False) -> None:
        p.add_argument("--dataset", required=True, choices=DATASET_NAMES)
        p.add_argument("--data-root", help="dataset root (overrides REHAVERSE_ML_DATA_ROOT and ml/data)")
        p.add_argument("--config", help="dataset config JSON (default configs/datasets_v2.json)")
        p.add_argument("--seed", type=int, help="override the configured seed")
        p.add_argument("--out", required=out_required, help="output path")

    common(sub.add_parser("validate", help="load and validate; print aggregate counts"))
    common(sub.add_parser("inventory", help="write the LOCAL per-recording inventory (ignored data root)"))
    common(sub.add_parser("publish-summary", help="write a sanitized aggregate summary"), out_required=True)
    make = sub.add_parser("make-folds", help="build, validate and freeze subject-grouped outer folds")
    common(make)
    make.add_argument("--summary-out", help="also write the aggregate split summary here")
    check = sub.add_parser("check-folds", help="validate a frozen split manifest against current data")
    common(check)
    check.add_argument("--manifest", required=True, help="split manifest JSON")
    return parser


COMMANDS = {
    "validate": cmd_validate,
    "inventory": cmd_inventory,
    "publish-summary": cmd_publish_summary,
    "make-folds": cmd_make_folds,
    "check-folds": cmd_check_folds,
}


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return COMMANDS[args.command](args)


if __name__ == "__main__":
    raise SystemExit(main())
