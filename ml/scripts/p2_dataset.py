"""P2 dataset CLI: validate, inventory and publish sanitized summaries.

Run from ``ml/``::

    python scripts/p2_dataset.py validate --dataset uiprmd
    python scripts/p2_dataset.py inventory --dataset uiprmd [--out PATH]
    python scripts/p2_dataset.py publish-summary --dataset uiprmd --out PATH
    python scripts/p2_dataset.py validate --dataset synthetic   # development only

Common options: ``--data-root`` (else REHAVERSE_ML_DATA_ROOT, else ml/data),
``--config`` (default configs/datasets_v1.json), ``--seed``.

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
    task = get_task(args.dataset, config, seed=args.seed or 0)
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


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="p2_dataset", description="P2 dataset validation and inventory CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    def common(p: argparse.ArgumentParser, out_required: bool = False) -> None:
        p.add_argument("--dataset", required=True, choices=DATASET_NAMES)
        p.add_argument("--data-root", help="dataset root (overrides REHAVERSE_ML_DATA_ROOT and ml/data)")
        p.add_argument("--config", help="dataset config JSON (default configs/datasets_v1.json)")
        p.add_argument("--seed", type=int, help="override the configured seed")
        p.add_argument("--out", required=out_required, help="output path")

    common(sub.add_parser("validate", help="load and validate; print aggregate counts"))
    common(sub.add_parser("inventory", help="write the LOCAL per-recording inventory (ignored data root)"))
    common(sub.add_parser("publish-summary", help="write a sanitized aggregate summary"), out_required=True)
    return parser


COMMANDS = {"validate": cmd_validate, "inventory": cmd_inventory, "publish-summary": cmd_publish_summary}


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return COMMANDS[args.command](args)


if __name__ == "__main__":
    raise SystemExit(main())
