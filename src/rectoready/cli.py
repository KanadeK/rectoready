"""Command-line interface for RectoReady."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import NoReturn

from rectoready import __version__
from rectoready.model import InputError, initialize_manifest, load_manifest
from rectoready.planner import compile_shots
from rectoready.render import write_plan_artifacts


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="rectoready",
        description="Plan and reconcile bound-volume captures before OCR.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)

    init_parser = commands.add_parser("init", help="Create an editable physical-leaf manifest.")
    init_parser.add_argument("--volume-id", required=True)
    init_parser.add_argument("--leaves", required=True, type=int)
    init_parser.add_argument("--output", required=True, type=Path)

    plan_parser = commands.add_parser("plan", help="Compile a physical capture plan.")
    plan_parser.add_argument("manifest", type=Path)
    plan_parser.add_argument("--out", required=True, type=Path)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command == "init":
            initialize_manifest(args.output, volume_id=args.volume_id, leaf_count=args.leaves)
            print(f"Created {args.output.name} with {args.leaves} physical leaves.")
        else:
            manifest = load_manifest(args.manifest)
            write_plan_artifacts(manifest, args.out)
            print(f"Planned {len(compile_shots(manifest))} shots in {args.out.name}.")
    except InputError as error:
        print(f"RectoReady input error: {error}", file=sys.stderr)
        print(f"Fix: {error.repair}", file=sys.stderr)
        return 2
    return 0


def entrypoint() -> NoReturn:
    raise SystemExit(main())
