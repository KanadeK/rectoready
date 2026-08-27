from __future__ import annotations

import json
from pathlib import Path

import pytest

from rectoready.model import Leaf, Manifest, Surface


def sample_manifest() -> Manifest:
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


def test_plan_renderers_share_one_exact_domain_result() -> None:
    from rectoready.planner import compile_shots
    from rectoready.render import render_plan_csv, render_plan_html, render_plan_json

    manifest = sample_manifest()
    shots = compile_shots(manifest)

    document = json.loads(render_plan_json(manifest, shots))
    assert document == {
        "schema_version": 1,
        "volume_id": "field-notes",
        "title": "Field & Notes",
        "shots": [
            {
                "shot_id": "shot-0001",
                "kind": "single",
                "items": [{"id": "leaf-1-r", "label": "page 1", "position": "center"}],
            },
            {
                "shot_id": "shot-0002",
                "kind": "single",
                "items": [{"id": "leaf-1-v", "label": "page 2", "position": "center"}],
            },
        ],
    }
    assert render_plan_csv(shots) == (
        "shot_id,kind,item_id,label,position\n"
        "shot-0001,single,leaf-1-r,page 1,center\n"
        "shot-0002,single,leaf-1-v,page 2,center\n"
    )
    html = render_plan_html(manifest, shots)
    assert "<title>Capture plan: Field &amp; Notes</title>" in html
    assert "shot-0001" in html
    assert "page 1" in html


def test_writing_plan_artifacts_is_deterministic_and_refuses_overwrite(
    tmp_path: Path,
) -> None:
    from rectoready.model import InputError
    from rectoready.render import write_plan_artifacts

    first = tmp_path / "first"
    second = tmp_path / "second"

    first_paths = write_plan_artifacts(sample_manifest(), first)
    second_paths = write_plan_artifacts(sample_manifest(), second)

    assert tuple(path.name for path in first_paths) == (
        "plan.json",
        "shot-list.csv",
        "report.html",
    )
    assert [path.read_bytes() for path in first_paths] == [
        path.read_bytes() for path in second_paths
    ]
    with pytest.raises(InputError, match="already exists"):
        write_plan_artifacts(sample_manifest(), first)


def test_plan_artifacts_report_an_unwritable_output_boundary(tmp_path: Path) -> None:
    from rectoready.model import InputError
    from rectoready.render import write_plan_artifacts

    output_file = tmp_path / "not-a-directory"
    output_file.write_text("occupied", encoding="utf-8")

    with pytest.raises(InputError, match="cannot create output directory") as raised:
        write_plan_artifacts(sample_manifest(), output_file)

    assert "writable directory" in raised.value.repair
