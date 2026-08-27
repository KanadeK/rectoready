from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).parents[1]


def test_readme_contains_the_required_public_contract() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")

    for heading in (
        "## 60-second quick start",
        "## Install",
        "## Who this is for",
        "## Commands",
        "## Finding codes",
        "## Known limitations",
        "## Troubleshooting",
    ):
        assert heading in readme
    for command in (
        "python -m pip install .",
        "rectoready plan examples/field-notes/manifest.json",
        "rectoready reconcile examples/field-notes/manifest.json",
    ):
        assert command in readme
    assert "implementation are in progress" not in readme


def test_public_markdown_has_no_broken_relative_links() -> None:
    documents = (
        ROOT / "README.md",
        ROOT / "CONTRIBUTING.md",
        ROOT / "SECURITY.md",
        *sorted((ROOT / "docs").rglob("*.md")),
    )

    for document in documents:
        content = document.read_text(encoding="utf-8")
        for target in re.findall(r"\[[^]]+\]\(([^)]+)\)", content):
            if "://" in target or target.startswith("#"):
                continue
            relative = target.split("#", maxsplit=1)[0]
            assert (document.parent / relative).exists(), f"broken link in {document}: {target}"


def test_release_policy_files_are_present() -> None:
    for relative in (
        "LICENSE",
        "CHANGELOG.md",
        "CONTRIBUTING.md",
        "SECURITY.md",
        "docs/releases/v0.1.0.md",
        "docs/decisions/0001-explicit-physical-leaf-model.md",
        "docs/formats-and-repairs.md",
        "docs/quickstart.zh-CN.md",
        "docs/troubleshooting.md",
    ):
        assert (ROOT / relative).is_file()
