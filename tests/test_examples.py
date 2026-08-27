from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
FIELD_NOTES = ROOT / "examples" / "field-notes"
ONE_LEAF = ROOT / "examples" / "one-leaf"


def reconcile_args(example: Path, log_name: str, output: Path) -> list[str]:
    return [
        "reconcile",
        str(example / "manifest.json"),
        str(example / log_name),
        "--capture-root",
        str(example / "captures"),
        "--out",
        str(output),
    ]


def capture_snapshot(example: Path) -> dict[str, bytes]:
    return {
        path.relative_to(example).as_posix(): path.read_bytes()
        for path in sorted((example / "captures").rglob("*"))
        if path.is_file()
    }


def test_six_leaf_example_plans_and_reconciles_real_files(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from rectoready.cli import main

    before = capture_snapshot(FIELD_NOTES)
    plan_output = tmp_path / "plan"
    reconcile_output = tmp_path / "reconcile"

    assert main(["plan", str(FIELD_NOTES / "manifest.json"), "--out", str(plan_output)]) == 0
    assert main(reconcile_args(FIELD_NOTES, "complete.csv", reconcile_output)) == 0

    assert "Planned 8 shots" in capsys.readouterr().out
    assert len(json.loads((plan_output / "plan.json").read_text(encoding="utf-8"))["shots"]) == 8
    assert (
        json.loads((reconcile_output / "reconcile.json").read_text(encoding="utf-8"))["complete"]
        is True
    )
    assert "field-notes-1912__shot-0008.pgm" in (reconcile_output / "rename.csv").read_text(
        encoding="utf-8"
    )
    assert "Capture plan:" in (plan_output / "report.html").read_text(encoding="utf-8")
    assert "Complete" in (reconcile_output / "report.html").read_text(encoding="utf-8")
    assert capture_snapshot(FIELD_NOTES) == before


def test_one_leaf_boundary_has_two_real_shots(tmp_path: Path) -> None:
    from rectoready.cli import main

    plan_output = tmp_path / "plan"
    reconcile_output = tmp_path / "reconcile"

    assert main(["plan", str(ONE_LEAF / "manifest.json"), "--out", str(plan_output)]) == 0
    assert main(reconcile_args(ONE_LEAF, "complete.csv", reconcile_output)) == 0

    assert (plan_output / "shot-list.csv").read_text(encoding="utf-8").count("shot-") == 2


@pytest.mark.parametrize(
    ("log_name", "expected_code"),
    (("missing-shot.csv", "RR101"), ("duplicate-shot.csv", "RR102")),
)
def test_failure_examples_return_one_with_a_concrete_repair(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    log_name: str,
    expected_code: str,
) -> None:
    from rectoready.cli import main

    output = tmp_path / log_name.removesuffix(".csv")

    assert main(reconcile_args(FIELD_NOTES, log_name, output)) == 1

    stdout = capsys.readouterr().out
    assert expected_code in stdout
    assert "Fix:" in stdout
    findings = json.loads((output / "reconcile.json").read_text(encoding="utf-8"))["findings"]
    assert any(finding["code"] == expected_code for finding in findings)
    assert "Needs repair" in (output / "report.html").read_text(encoding="utf-8")
    assert (output / "rename.csv").read_text(encoding="utf-8") == ("source,target,shot_id\n")
