"""Command-line interface for RectoReady."""

from __future__ import annotations

import argparse
from collections.abc import Sequence
from typing import NoReturn

from rectoready import __version__


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="rectoready",
        description="Plan and reconcile bound-volume captures before OCR.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.parse_args(argv)
    return 0


def entrypoint() -> NoReturn:
    raise SystemExit(main())
