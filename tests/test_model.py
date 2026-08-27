from __future__ import annotations

import json
from pathlib import Path

import pytest


def valid_manifest_data() -> dict[str, object]:
    return {
        "schema_version": 1,
        "volume_id": "field-notes-1912",
        "title": "Field Notes, 1912",
        "leaves": [
            {
                "id": "cover",
                "recto": {"id": "cover-r", "label": "front cover"},
                "verso": {"id": "cover-v", "label": "inside front cover"},
            },
            {
                "id": "leaf-001",
                "recto": {"id": "leaf-001-r", "label": "page 1"},
                "verso": {"id": "leaf-001-v", "label": "page 2"},
            },
        ],
        "extra_captures": [
            {
                "id": "map-open",
                "after_surface": "leaf-001-v",
                "label": "foldout map fully opened",
            }
        ],
    }


def write_manifest(path: Path, data: dict[str, object]) -> None:
    path.write_text(json.dumps(data), encoding="utf-8")


def test_load_manifest_returns_immutable_domain_model(tmp_path: Path) -> None:
    from rectoready.model import load_manifest

    source = tmp_path / "volume.json"
    write_manifest(source, valid_manifest_data())

    manifest = load_manifest(source)

    assert manifest.volume_id == "field-notes-1912"
    assert manifest.title == "Field Notes, 1912"
    assert tuple(leaf.id for leaf in manifest.leaves) == ("cover", "leaf-001")
    assert manifest.leaves[0].recto.id == "cover-r"
    assert manifest.extra_captures[0].after_surface == "leaf-001-v"


def test_unknown_manifest_key_fails_with_a_specific_repair(tmp_path: Path) -> None:
    from rectoready.model import InputError, load_manifest

    data = valid_manifest_data()
    data["reading_direction"] = "ltr"
    source = tmp_path / "unknown-key.json"
    write_manifest(source, data)

    with pytest.raises(InputError, match="unknown key 'reading_direction'") as raised:
        load_manifest(source)

    assert "Remove or correct" in raised.value.repair


@pytest.mark.parametrize(
    ("mutation", "message"),
    [
        ("leaf", "duplicate leaf id 'cover'"),
        ("surface", "duplicate surface id 'cover-r'"),
        ("extra", "duplicate extra capture id 'map-open'"),
    ],
)
def test_duplicate_ids_fail_fast(tmp_path: Path, mutation: str, message: str) -> None:
    from rectoready.model import InputError, load_manifest

    data = valid_manifest_data()
    leaves = data["leaves"]
    extras = data["extra_captures"]
    assert isinstance(leaves, list)
    assert isinstance(extras, list)
    if mutation == "leaf":
        assert isinstance(leaves[1], dict)
        leaves[1]["id"] = "cover"
    elif mutation == "surface":
        assert isinstance(leaves[1], dict)
        recto = leaves[1]["recto"]
        assert isinstance(recto, dict)
        recto["id"] = "cover-r"
    else:
        extras.append(dict(extras[0]))
    source = tmp_path / f"duplicate-{mutation}.json"
    write_manifest(source, data)

    with pytest.raises(InputError, match=message):
        load_manifest(source)


def test_unknown_extra_capture_surface_fails_fast(tmp_path: Path) -> None:
    from rectoready.model import InputError, load_manifest

    data = valid_manifest_data()
    extras = data["extra_captures"]
    assert isinstance(extras, list)
    assert isinstance(extras[0], dict)
    extras[0]["after_surface"] = "missing-surface"
    source = tmp_path / "bad-reference.json"
    write_manifest(source, data)

    with pytest.raises(InputError, match="unknown surface 'missing-surface'"):
        load_manifest(source)


def test_empty_leaf_list_is_rejected_without_output(tmp_path: Path) -> None:
    from rectoready.model import InputError, load_manifest

    data = valid_manifest_data()
    data["leaves"] = []
    source = tmp_path / "empty.json"
    write_manifest(source, data)

    with pytest.raises(InputError, match="at least one leaf"):
        load_manifest(source)


def test_invalid_identifier_explains_the_allowed_format(tmp_path: Path) -> None:
    from rectoready.model import InputError, load_manifest

    data = valid_manifest_data()
    data["volume_id"] = "Field Notes"
    source = tmp_path / "bad-id.json"
    write_manifest(source, data)

    with pytest.raises(InputError, match="lowercase letters, digits, and single hyphens"):
        load_manifest(source)


def test_malformed_json_is_reported_as_input_error(tmp_path: Path) -> None:
    from rectoready.model import InputError, load_manifest

    source = tmp_path / "broken.json"
    source.write_text('{"schema_version":', encoding="utf-8")

    with pytest.raises(InputError, match="invalid JSON") as raised:
        load_manifest(source)

    assert "valid UTF-8 JSON" in raised.value.repair


def test_init_manifest_round_trips_and_refuses_overwrite(tmp_path: Path) -> None:
    from rectoready.model import InputError, initialize_manifest, load_manifest

    destination = tmp_path / "new-volume.json"

    initialize_manifest(destination, volume_id="lab-book", leaf_count=2)
    manifest = load_manifest(destination)

    assert manifest.title == "lab-book"
    assert tuple(leaf.id for leaf in manifest.leaves) == ("leaf-001", "leaf-002")
    assert manifest.leaves[1].verso.label == "leaf 002 verso"
    with pytest.raises(InputError, match="already exists"):
        initialize_manifest(destination, volume_id="lab-book", leaf_count=3)


def test_init_rejects_non_positive_leaf_count_before_writing(tmp_path: Path) -> None:
    from rectoready.model import InputError, initialize_manifest

    destination = tmp_path / "invalid.json"

    with pytest.raises(InputError, match="positive integer"):
        initialize_manifest(destination, volume_id="lab-book", leaf_count=0)

    assert not destination.exists()
