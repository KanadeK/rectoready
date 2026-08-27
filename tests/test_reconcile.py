from __future__ import annotations

from pathlib import Path

import pytest

from rectoready.model import Leaf, Manifest, Surface


def two_leaf_manifest() -> Manifest:
    return Manifest(
        schema_version=1,
        volume_id="field-notes",
        title="Field Notes",
        leaves=(
            Leaf(
                id="leaf-1",
                recto=Surface(id="leaf-1-r", label="page 1"),
                verso=Surface(id="leaf-1-v", label="page 2"),
            ),
            Leaf(
                id="leaf-2",
                recto=Surface(id="leaf-2-r", label="page 3"),
                verso=Surface(id="leaf-2-v", label="page 4"),
            ),
        ),
        extra_captures=(),
    )


def write_log(path: Path, rows: tuple[tuple[str, str], ...]) -> None:
    content = "filename,shot_id\n" + "".join(
        f"{filename},{shot_id}\n" for filename, shot_id in rows
    )
    path.write_text(content, encoding="utf-8", newline="\n")


def create_capture(root: Path, filename: str, content: bytes = b"P2\n1 1\n255\n0\n") -> None:
    destination = root / filename
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(content)


def test_complete_log_maps_real_files_to_canonical_names_without_mutation(
    tmp_path: Path,
) -> None:
    from rectoready.reconcile import reconcile

    root = tmp_path / "captures"
    root.mkdir()
    rows = (
        ("IMG_1001.PGM", "shot-0001"),
        ("IMG_1002.PGM", "shot-0002"),
        ("nested/IMG_1003.PGM", "shot-0003"),
    )
    before: dict[str, bytes] = {}
    for filename, _ in rows:
        create_capture(root, filename)
        before[filename] = (root / filename).read_bytes()
    capture_log = tmp_path / "captures.csv"
    write_log(capture_log, rows)

    result = reconcile(two_leaf_manifest(), capture_log, root)

    assert result.complete is True
    assert result.findings == ()
    assert tuple((entry.source, entry.target, entry.shot_id) for entry in result.renames) == (
        ("IMG_1001.PGM", "field-notes__shot-0001.pgm", "shot-0001"),
        ("IMG_1002.PGM", "field-notes__shot-0002.pgm", "shot-0002"),
        ("nested/IMG_1003.PGM", "field-notes__shot-0003.pgm", "shot-0003"),
    )
    assert {filename: (root / filename).read_bytes() for filename, _ in rows} == before


@pytest.mark.parametrize(
    ("rows", "expected_code", "expected_subject"),
    [
        (
            (("one.pgm", "shot-0001"), ("three.pgm", "shot-0003")),
            "RR101",
            "shot-0002",
        ),
        (
            (
                ("one.pgm", "shot-0001"),
                ("two-a.pgm", "shot-0002"),
                ("two-b.pgm", "shot-0002"),
                ("three.pgm", "shot-0003"),
            ),
            "RR102",
            "shot-0002",
        ),
        (
            (
                ("one.pgm", "shot-0001"),
                ("two.pgm", "shot-0002"),
                ("surprise.pgm", "shot-9999"),
                ("three.pgm", "shot-0003"),
            ),
            "RR103",
            "shot-9999",
        ),
        (
            (
                ("same.pgm", "shot-0001"),
                ("same.pgm", "shot-0002"),
                ("three.pgm", "shot-0003"),
            ),
            "RR104",
            "same.pgm",
        ),
        (
            (
                ("two.pgm", "shot-0002"),
                ("one.pgm", "shot-0001"),
                ("three.pgm", "shot-0003"),
            ),
            "RR105",
            "shot-0001",
        ),
    ],
)
def test_structural_capture_findings_are_stable(
    tmp_path: Path,
    rows: tuple[tuple[str, str], ...],
    expected_code: str,
    expected_subject: str,
) -> None:
    from rectoready.reconcile import reconcile

    root = tmp_path / "captures"
    root.mkdir()
    for filename, _ in rows:
        create_capture(root, filename)
    capture_log = tmp_path / "captures.csv"
    write_log(capture_log, rows)

    result = reconcile(two_leaf_manifest(), capture_log, root)

    finding = next(finding for finding in result.findings if finding.code == expected_code)
    assert finding.subject == expected_subject
    assert finding.name
    assert finding.repair
    assert result.complete is False
    assert result.renames == ()


@pytest.mark.parametrize(
    ("filename", "content", "expected_code"),
    [
        ("missing.pgm", None, "RR106"),
        ("empty.pgm", b"", "RR107"),
    ],
)
def test_real_file_findings_distinguish_missing_and_empty(
    tmp_path: Path, filename: str, content: bytes | None, expected_code: str
) -> None:
    from rectoready.reconcile import reconcile

    root = tmp_path / "captures"
    root.mkdir()
    create_capture(root, "two.pgm")
    create_capture(root, "three.pgm")
    if content is not None:
        create_capture(root, filename, content)
    capture_log = tmp_path / "captures.csv"
    write_log(
        capture_log,
        (
            (filename, "shot-0001"),
            ("two.pgm", "shot-0002"),
            ("three.pgm", "shot-0003"),
        ),
    )

    result = reconcile(two_leaf_manifest(), capture_log, root)

    assert tuple(finding.code for finding in result.findings) == (expected_code,)
    assert result.findings[0].subject == filename


@pytest.mark.parametrize("filename", ("../outside.pgm", "C:/outside.pgm", "/outside.pgm"))
def test_path_escape_is_invalid_input_not_a_finding(tmp_path: Path, filename: str) -> None:
    from rectoready.model import InputError
    from rectoready.reconcile import reconcile

    root = tmp_path / "captures"
    root.mkdir()
    capture_log = tmp_path / "captures.csv"
    write_log(capture_log, ((filename, "shot-0001"),))

    with pytest.raises(InputError, match="must stay inside capture root") as raised:
        reconcile(two_leaf_manifest(), capture_log, root)

    assert "relative filename" in raised.value.repair


def test_capture_log_requires_the_exact_two_column_header(tmp_path: Path) -> None:
    from rectoready.model import InputError
    from rectoready.reconcile import reconcile

    root = tmp_path / "captures"
    root.mkdir()
    capture_log = tmp_path / "captures.csv"
    capture_log.write_text("shot_id,filename\nshot-0001,one.pgm\n", encoding="utf-8")

    with pytest.raises(InputError, match="exact header") as raised:
        reconcile(two_leaf_manifest(), capture_log, root)

    assert "filename,shot_id" in raised.value.repair
