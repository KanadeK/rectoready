"""Run the complete local, CI, packaging, and installed-entry acceptance gate."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parents[1].resolve()
CHECK_ROOT = ROOT / "build" / "check"
EXAMPLES = ROOT / "examples"


def run(command: list[str], *, expected: int = 0) -> subprocess.CompletedProcess[str]:
    print(f"\n> {' '.join(command)}", flush=True)
    completed = subprocess.run(
        command,
        cwd=ROOT,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        check=False,
    )
    if completed.stdout:
        print(completed.stdout, end="")
    if completed.stderr:
        print(completed.stderr, end="", file=sys.stderr)
    if completed.returncode != expected:
        raise SystemExit(
            f"command exited {completed.returncode}; expected {expected}: {' '.join(command)}"
        )
    return completed


def python_in(environment: Path) -> Path:
    if sys.platform == "win32":
        return environment / "Scripts" / "python.exe"
    return environment / "bin" / "python"


def console_in(environment: Path) -> Path:
    if sys.platform == "win32":
        return environment / "Scripts" / "rectoready.exe"
    return environment / "bin" / "rectoready"


def reconcile_arguments(example: Path, log: str, output: Path) -> list[str]:
    return [
        "reconcile",
        str(example / "manifest.json"),
        str(example / log),
        "--capture-root",
        str(example / "captures"),
        "--out",
        str(output),
    ]


def reconcile_command(executable: str, example: Path, log: str, output: Path) -> list[str]:
    return [executable, *reconcile_arguments(example, log, output)]


def module_command(python: str, arguments: list[str]) -> list[str]:
    return [python, "-m", "rectoready", *arguments]


def main() -> int:
    uv = shutil.which("uv")
    if uv is None:
        raise SystemExit("uv is required; install it from https://docs.astral.sh/uv/")

    build_root = CHECK_ROOT.parent.resolve()
    try:
        build_root.relative_to(ROOT)
    except ValueError as error:
        raise SystemExit(
            f"refusing to use build directory outside repository: {build_root}"
        ) from error
    if CHECK_ROOT.exists():
        if CHECK_ROOT.resolve().parent != build_root:
            raise SystemExit(f"refusing to clean unexpected path: {CHECK_ROOT}")
        shutil.rmtree(CHECK_ROOT)
    CHECK_ROOT.mkdir(parents=True)

    current_python = sys.executable
    run([uv, "lock", "--check"])
    run([uv, "audit", "--frozen", "--preview-features", "audit-command"])
    run([current_python, "-m", "ruff", "format", "--check", "."])
    run([current_python, "-m", "ruff", "check", "."])
    run([current_python, "-m", "mypy", "src", "tests", "scripts"])
    run(
        [
            current_python,
            "-m",
            "pytest",
            "-q",
            "--basetemp",
            str(CHECK_ROOT / "pytest"),
        ]
    )

    field_notes = EXAMPLES / "field-notes"
    one_leaf = EXAMPLES / "one-leaf"
    example_output = CHECK_ROOT / "examples"
    run(
        module_command(
            current_python,
            [
                "plan",
                str(field_notes / "manifest.json"),
                "--out",
                str(example_output / "plan"),
            ],
        )
    )
    run(
        module_command(
            current_python,
            reconcile_arguments(field_notes, "complete.csv", example_output / "complete"),
        )
    )
    run(
        module_command(
            current_python,
            reconcile_arguments(one_leaf, "complete.csv", example_output / "one-leaf"),
        )
    )
    missing = run(
        module_command(
            current_python,
            reconcile_arguments(field_notes, "missing-shot.csv", example_output / "missing"),
        ),
        expected=1,
    )
    duplicate = run(
        module_command(
            current_python,
            reconcile_arguments(field_notes, "duplicate-shot.csv", example_output / "duplicate"),
        ),
        expected=1,
    )
    if "RR101" not in missing.stdout or "Fix:" not in missing.stdout:
        raise SystemExit("missing-shot example did not emit RR101 with a repair")
    if "RR102" not in duplicate.stdout or "Fix:" not in duplicate.stdout:
        raise SystemExit("duplicate-shot example did not emit RR102 with a repair")

    distributions = CHECK_ROOT / "dist"
    run([uv, "build", "--no-sources", "--out-dir", str(distributions)])
    wheels = tuple(distributions.glob("*.whl"))
    source_distributions = tuple(distributions.glob("*.tar.gz"))
    if len(wheels) != 1 or len(source_distributions) != 1:
        raise SystemExit("build must produce exactly one wheel and one source distribution")

    release_one = CHECK_ROOT / "release-one"
    release_two = CHECK_ROOT / "release-two"
    run([current_python, str(ROOT / "scripts" / "release.py"), "--out", str(release_one)])
    run([current_python, str(ROOT / "scripts" / "release.py"), "--out", str(release_two)])
    for name in ("rectoready.pyz", "rectoready-examples-v0.1.0.zip"):
        if (release_one / name).read_bytes() != (release_two / name).read_bytes():
            raise SystemExit(f"release asset is not byte-deterministic: {name}")
    bundled_root = CHECK_ROOT / "bundled-examples"
    shutil.unpack_archive(
        release_one / "rectoready-examples-v0.1.0.zip",
        bundled_root,
    )
    bundled_field_notes = bundled_root / "examples" / "field-notes"
    bundled_one_leaf = bundled_root / "examples" / "one-leaf"

    installed_environment = CHECK_ROOT / "installed-environment"
    run([current_python, "-m", "venv", str(installed_environment)])
    installed_python = python_in(installed_environment)
    run(
        [
            str(installed_python),
            "-m",
            "pip",
            "install",
            "--disable-pip-version-check",
            "--no-deps",
            str(wheels[0]),
        ]
    )
    installed_console = str(console_in(installed_environment))
    run([installed_console, "--version"])
    installed_output = CHECK_ROOT / "installed-output"
    run(
        [
            installed_console,
            "plan",
            str(bundled_field_notes / "manifest.json"),
            "--out",
            str(installed_output / "plan"),
        ]
    )
    run(
        reconcile_command(
            installed_console,
            bundled_field_notes,
            "complete.csv",
            installed_output / "reconcile",
        )
    )

    standalone_environment = CHECK_ROOT / "standalone-environment"
    run([current_python, "-m", "venv", str(standalone_environment)])
    standalone_python = str(python_in(standalone_environment))
    zipapp = str(release_one / "rectoready.pyz")
    run([standalone_python, zipapp, "--version"])
    standalone_output = CHECK_ROOT / "standalone-output"
    run(
        [
            standalone_python,
            zipapp,
            "plan",
            str(bundled_one_leaf / "manifest.json"),
            "--out",
            str(standalone_output / "plan"),
        ]
    )
    run(
        [
            standalone_python,
            zipapp,
            *reconcile_arguments(
                bundled_one_leaf,
                "complete.csv",
                standalone_output / "reconcile",
            ),
        ]
    )

    print("\nRECTOREADY_CHECK=PASS")
    print(f"wheel={wheels[0]}")
    print(f"sdist={source_distributions[0]}")
    print(f"zipapp={release_one / 'rectoready.pyz'}")
    print(f"examples={release_one / 'rectoready-examples-v0.1.0.zip'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
