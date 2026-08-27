from __future__ import annotations

import json
from pathlib import Path

import pytest

from rectoready.model import Leaf, Manifest, Surface


def manifest() -> Manifest:
    return Manifest(
        schema_version=1,
        volume_id="field-notes",
        title="Field & Notes",
        leaves=(
            Leaf(
                id="leaf-1",
                recto=Surface(id="leaf-1-r", label="page 1"),
                verso=Surface(id="leaf-1-v", label="page 2"),
            ),
        ),
        extra_captures=(),
    )


def reconcile_result(tmp_path: Path, *, missing_second: bool = False) -> object:
    from rectoready.reconcile import reconcile

    root = tmp_path / "captures"
    root.mkdir()
    (root / "IMG_1.PGM").write_bytes(b"P2\n1 1\n255\n0\n")
    rows = "IMG_1.PGM,shot-0001\n"
    if not missing_second:
        (root / "IMG_2.PGM").write_bytes(b"P2\n1 1\n255\n1\n")
        rows += "IMG_2.PGM,shot-0002\n"
    capture_log = tmp_path / "captures.csv"
    capture_log.write_text("filename,shot_id\n" + rows, encoding="utf-8", newline="\n")
    return reconcile(manifest(), capture_log, root)


def test_reconcile_renderers_expose_complete_relative_mapping(tmp_path: Path) -> None:
    from rectoready.reconcile import ReconcileResult
    from rectoready.render import (
        render_reconcile_html,
        render_reconcile_json,
        render_rename_csv,
    )

    result = reconcile_result(tmp_path)
    assert isinstance(result, ReconcileResult)

    document = json.loads(render_reconcile_json(result))
    assert document["complete"] is True
    assert document["expected_shots"] == ["shot-0001", "shot-0002"]
    assert document["observed_rows"] == [
        {"filename": "IMG_1.PGM", "shot_id": "shot-0001"},
        {"filename": "IMG_2.PGM", "shot_id": "shot-0002"},
    ]
    assert document["findings"] == []
    assert document["renames"][0] == {
        "source": "IMG_1.PGM",
        "target": "field-notes__shot-0001.pgm",
        "shot_id": "shot-0001",
    }
    assert str(tmp_path) not in render_reconcile_json(result)
    assert render_rename_csv(result) == (
        "source,target,shot_id\n"
        "IMG_1.PGM,field-notes__shot-0001.pgm,shot-0001\n"
        "IMG_2.PGM,field-notes__shot-0002.pgm,shot-0002\n"
    )
    html = render_reconcile_html(result)
    assert "<title>Reconciliation: Field &amp; Notes</title>" in html
    assert "Complete" in html


def test_finding_report_contains_actionable_repairs_and_no_partial_renames(
    tmp_path: Path,
) -> None:
    from rectoready.reconcile import ReconcileResult
    from rectoready.render import (
        render_reconcile_html,
        render_reconcile_json,
        render_rename_csv,
    )

    result = reconcile_result(tmp_path, missing_second=True)
    assert isinstance(result, ReconcileResult)

    document = json.loads(render_reconcile_json(result))
    assert document["complete"] is False
    assert document["findings"][0]["code"] == "RR101"
    assert document["findings"][0]["repair"]
    assert document["renames"] == []
    assert render_rename_csv(result) == "source,target,shot_id\n"
    html = render_reconcile_html(result)
    assert "Needs repair" in html
    assert "RR101 MISSING_SHOT" in html
    assert "Fix:" in html


def test_reconcile_artifact_writer_emits_exact_files_and_refuses_overwrite(
    tmp_path: Path,
) -> None:
    from rectoready.model import InputError
    from rectoready.reconcile import ReconcileResult
    from rectoready.render import write_reconcile_artifacts

    result = reconcile_result(tmp_path)
    assert isinstance(result, ReconcileResult)
    output = tmp_path / "report"

    paths = write_reconcile_artifacts(result, output)

    assert tuple(path.name for path in paths) == (
        "reconcile.json",
        "rename.csv",
        "report.html",
    )
    with pytest.raises(InputError, match="already exists"):
        write_reconcile_artifacts(result, output)
