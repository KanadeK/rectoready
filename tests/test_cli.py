from __future__ import annotations

import sys

import pytest


def test_version_flag_prints_public_version(capsys: pytest.CaptureFixture[str]) -> None:
    from rectoready.cli import main

    with pytest.raises(SystemExit) as raised:
        main(["--version"])

    assert raised.value.code == 0
    assert capsys.readouterr().out == "rectoready 0.1.0\n"


def test_empty_cli_is_currently_a_noop() -> None:
    from rectoready.cli import main

    assert main([]) == 0


def test_entrypoint_exits_with_main_result(monkeypatch: pytest.MonkeyPatch) -> None:
    from rectoready.cli import entrypoint

    monkeypatch.setattr(sys, "argv", ["rectoready"])
    with pytest.raises(SystemExit) as raised:
        entrypoint()

    assert raised.value.code == 0
