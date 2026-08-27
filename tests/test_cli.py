from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest


def test_version_flag_prints_public_version(capsys: pytest.CaptureFixture[str]) -> None:
    from rectoready.cli import main

    with pytest.raises(SystemExit) as raised:
        main(["--version"])

    assert raised.value.code == 0
    assert capsys.readouterr().out == "rectoready 0.1.0\n"


def test_bare_cli_requires_a_command(capsys: pytest.CaptureFixture[str]) -> None:
    from rectoready.cli import main

    with pytest.raises(SystemExit) as raised:
        main([])

    assert raised.value.code == 2
    assert "required" in capsys.readouterr().err


def test_entrypoint_exits_with_main_result(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    from rectoready.cli import entrypoint

    output = tmp_path / "volume.json"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "rectoready",
            "init",
            "--volume-id",
            "field-notes",
            "--leaves",
            "1",
            "--output",
            str(output),
        ],
    )
    with pytest.raises(SystemExit) as raised:
        entrypoint()

    assert raised.value.code == 0
    assert output.exists()


def test_init_cli_reports_repair_and_exit_two(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from rectoready.cli import main

    output = tmp_path / "invalid.json"

    assert (
        main(
            [
                "init",
                "--volume-id",
                "field-notes",
                "--leaves",
                "0",
                "--output",
                str(output),
            ]
        )
        == 2
    )
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "RectoReady input error:" in captured.err
    assert "Fix:" in captured.err
    assert not output.exists()


def test_plan_cli_writes_the_three_public_artifacts(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from rectoready.cli import main

    manifest = tmp_path / "volume.json"
    manifest.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "volume_id": "field-notes",
                "title": "Field Notes",
                "leaves": [
                    {
                        "id": "leaf-1",
                        "recto": {"id": "leaf-1-r", "label": "page 1"},
                        "verso": {"id": "leaf-1-v", "label": "page 2"},
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    output = tmp_path / "plan"

    assert main(["plan", str(manifest), "--out", str(output)]) == 0

    assert {path.name for path in output.iterdir()} == {
        "plan.json",
        "shot-list.csv",
        "report.html",
    }
    assert capsys.readouterr().out == "Planned 2 shots in plan.\n"


def test_plan_cli_rejects_invalid_manifest_without_output(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from rectoready.cli import main

    manifest = tmp_path / "broken.json"
    manifest.write_text("{}", encoding="utf-8")
    output = tmp_path / "plan"

    assert main(["plan", str(manifest), "--out", str(output)]) == 2

    assert not output.exists()
    assert "RectoReady input error:" in capsys.readouterr().err
