from __future__ import annotations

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
