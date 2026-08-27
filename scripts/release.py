"""Build deterministic standalone and example release assets."""

from __future__ import annotations

import argparse
import zipfile
from pathlib import Path

from rectoready import __version__

ROOT = Path(__file__).parents[1]
PACKAGE = ROOT / "src" / "rectoready"
EXAMPLES = ROOT / "examples"
ZIP_TIME = (2020, 1, 1, 0, 0, 0)


def _entry(name: str, *, executable: bool = False) -> zipfile.ZipInfo:
    info = zipfile.ZipInfo(name, date_time=ZIP_TIME)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.create_system = 3
    mode = 0o755 if executable else 0o644
    info.external_attr = mode << 16
    return info


def build_zipapp(output: Path) -> None:
    launcher = b"from rectoready.cli import entrypoint\nentrypoint()\n"
    with output.open("wb") as raw:
        raw.write(b"#!/usr/bin/env python3\n")
        with zipfile.ZipFile(raw, mode="w") as archive:
            archive.writestr(
                _entry("__main__.py"),
                launcher,
                compress_type=zipfile.ZIP_DEFLATED,
                compresslevel=9,
            )
            for source in sorted(PACKAGE.rglob("*.py")):
                name = source.relative_to(ROOT / "src").as_posix()
                archive.writestr(
                    _entry(name),
                    source.read_bytes(),
                    compress_type=zipfile.ZIP_DEFLATED,
                    compresslevel=9,
                )
    output.chmod(0o755)


def build_example_bundle(output: Path) -> None:
    with zipfile.ZipFile(output, mode="w") as archive:
        for source in sorted(EXAMPLES.rglob("*")):
            if not source.is_file():
                continue
            name = source.relative_to(ROOT).as_posix()
            archive.writestr(
                _entry(name),
                source.read_bytes(),
                compress_type=zipfile.ZIP_DEFLATED,
                compresslevel=9,
            )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    zipapp = args.out / "rectoready.pyz"
    examples = args.out / f"rectoready-examples-v{__version__}.zip"
    build_zipapp(zipapp)
    build_example_bundle(examples)
    print(f"Built {zipapp}")
    print(f"Built {examples}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
