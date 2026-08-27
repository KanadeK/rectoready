"""Capture-log parsing and reconciliation against real files."""

from __future__ import annotations

import csv
from collections import Counter
from dataclasses import dataclass
from pathlib import Path, PurePosixPath, PureWindowsPath

from rectoready.model import InputError, Manifest
from rectoready.planner import Shot, compile_shots


@dataclass(frozen=True, slots=True)
class CaptureRow:
    filename: str
    shot_id: str


@dataclass(frozen=True, slots=True)
class Finding:
    code: str
    name: str
    subject: str
    message: str
    repair: str


@dataclass(frozen=True, slots=True)
class RenameEntry:
    source: str
    target: str
    shot_id: str


@dataclass(frozen=True, slots=True)
class ReconcileResult:
    volume_id: str
    title: str
    shots: tuple[Shot, ...]
    rows: tuple[CaptureRow, ...]
    findings: tuple[Finding, ...]
    renames: tuple[RenameEntry, ...]
    complete: bool


def _input_error(message: str, repair: str) -> InputError:
    return InputError(message, repair)


def _read_capture_log(path: Path) -> tuple[CaptureRow, ...]:
    try:
        with path.open(encoding="utf-8-sig", newline="") as source:
            records = list(csv.reader(source, strict=True))
    except UnicodeDecodeError as error:
        raise _input_error(
            f"capture log '{path.name}' is not valid UTF-8",
            "Save the capture log as UTF-8 CSV and run the command again.",
        ) from error
    except csv.Error as error:
        raise _input_error(
            f"invalid CSV in capture log '{path.name}': {error}",
            "Correct the CSV quoting and keep exactly two columns per row.",
        ) from error
    except OSError as error:
        raise _input_error(
            f"cannot read capture log '{path.name}': {error.strerror or error}",
            "Check that the CSV file exists and is readable.",
        ) from error

    if not records or tuple(records[0]) != ("filename", "shot_id"):
        raise _input_error(
            "capture log must use the exact header 'filename,shot_id'",
            "Make the first CSV row exactly: filename,shot_id",
        )
    rows: list[CaptureRow] = []
    for line_number, record in enumerate(records[1:], start=2):
        if len(record) != 2 or not record[0] or not record[1]:
            raise _input_error(
                f"capture log row {line_number} must contain filename and shot_id",
                "Give every data row exactly two non-empty CSV values.",
            )
        rows.append(CaptureRow(filename=record[0], shot_id=record[1]))
    return tuple(rows)


def _capture_root(path: Path) -> Path:
    try:
        resolved = path.resolve(strict=True)
    except OSError as error:
        raise _input_error(
            f"cannot access capture root '{path.name}': {error.strerror or error}",
            "Pass an existing readable directory to --capture-root.",
        ) from error
    if not resolved.is_dir():
        raise _input_error(
            f"capture root '{path.name}' is not a directory",
            "Pass an existing readable directory to --capture-root.",
        )
    return resolved


def _capture_path(root: Path, filename: str) -> Path:
    portable = PurePosixPath(filename.replace("\\", "/"))
    windows = PureWindowsPath(filename)
    if portable.is_absolute() or windows.drive or ".." in portable.parts:
        raise _input_error(
            f"filename '{filename}' must stay inside capture root",
            "Use a relative filename without a drive, leading slash, or '..' segment.",
        )
    try:
        candidate = root.joinpath(*portable.parts).resolve(strict=False)
        candidate.relative_to(root)
    except (OSError, ValueError) as error:
        raise _input_error(
            f"filename '{filename}' must stay inside capture root",
            "Use a relative filename that resolves inside --capture-root.",
        ) from error
    return candidate


def _finding(code: str, name: str, subject: str, message: str, repair: str) -> Finding:
    return Finding(code=code, name=name, subject=subject, message=message, repair=repair)


def _structural_findings(shots: tuple[Shot, ...], rows: tuple[CaptureRow, ...]) -> list[Finding]:
    findings: list[Finding] = []
    expected_ids = tuple(shot.id for shot in shots)
    expected_set = set(expected_ids)
    shot_counts = Counter(row.shot_id for row in rows)

    for shot_id in expected_ids:
        if shot_counts[shot_id] == 0:
            findings.append(
                _finding(
                    "RR101",
                    "MISSING_SHOT",
                    shot_id,
                    f"No capture row names expected {shot_id}.",
                    f"Capture {shot_id} or add its existing filename to the log.",
                )
            )
        elif shot_counts[shot_id] > 1:
            findings.append(
                _finding(
                    "RR102",
                    "DUPLICATE_SHOT",
                    shot_id,
                    f"The capture log names {shot_id} {shot_counts[shot_id]} times.",
                    f"Keep exactly one intended capture row for {shot_id}.",
                )
            )

    seen_unexpected: set[str] = set()
    for row in rows:
        if row.shot_id not in expected_set and row.shot_id not in seen_unexpected:
            seen_unexpected.add(row.shot_id)
            findings.append(
                _finding(
                    "RR103",
                    "UNEXPECTED_SHOT",
                    row.shot_id,
                    f"The capture log names unknown shot {row.shot_id}.",
                    "Use a shot_id from plan.json or remove the unrelated row.",
                )
            )

    filename_counts = Counter(row.filename for row in rows)
    seen_filenames: set[str] = set()
    for row in rows:
        if filename_counts[row.filename] > 1 and row.filename not in seen_filenames:
            seen_filenames.add(row.filename)
            findings.append(
                _finding(
                    "RR104",
                    "DUPLICATE_FILE",
                    row.filename,
                    f"Filename {row.filename} is reused by multiple capture rows.",
                    "Map each source file to only one shot.",
                )
            )

    positions = {shot_id: index for index, shot_id in enumerate(expected_ids)}
    previous_position = -1
    for row in rows:
        if row.shot_id not in positions:
            continue
        position = positions[row.shot_id]
        if position < previous_position:
            findings.append(
                _finding(
                    "RR105",
                    "OUT_OF_ORDER",
                    row.shot_id,
                    f"Shot {row.shot_id} appears after a later expected shot.",
                    "Reorder the CSV rows to match shot-list.csv.",
                )
            )
            break
        previous_position = position
    return findings


def reconcile(manifest: Manifest, capture_log: Path, capture_root: Path) -> ReconcileResult:
    shots = compile_shots(manifest)
    rows = _read_capture_log(capture_log)
    root = _capture_root(capture_root)
    resolved_files = {row.filename: _capture_path(root, row.filename) for row in rows}
    findings = _structural_findings(shots, rows)

    checked_files: set[str] = set()
    for row in rows:
        if row.filename in checked_files:
            continue
        checked_files.add(row.filename)
        source = resolved_files[row.filename]
        try:
            if not source.is_file():
                findings.append(
                    _finding(
                        "RR106",
                        "MISSING_FILE",
                        row.filename,
                        f"Capture file {row.filename} is missing or not a regular file.",
                        "Restore the file under --capture-root or correct the filename.",
                    )
                )
            elif source.stat().st_size == 0:
                findings.append(
                    _finding(
                        "RR107",
                        "EMPTY_FILE",
                        row.filename,
                        f"Capture file {row.filename} is empty.",
                        "Replace it with the intended non-empty capture.",
                    )
                )
        except OSError as error:
            raise _input_error(
                f"cannot inspect capture file '{row.filename}': {error.strerror or error}",
                "Check file permissions under --capture-root and run the command again.",
            ) from error

    complete = not findings
    renames: tuple[RenameEntry, ...] = ()
    if complete:
        renames = tuple(
            RenameEntry(
                source=row.filename,
                target=f"{manifest.volume_id}__{row.shot_id}{Path(row.filename).suffix.lower()}",
                shot_id=row.shot_id,
            )
            for row in rows
        )
    return ReconcileResult(
        volume_id=manifest.volume_id,
        title=manifest.title,
        shots=shots,
        rows=rows,
        findings=tuple(findings),
        renames=renames,
        complete=complete,
    )
