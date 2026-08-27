"""Manifest domain records and strict JSON boundary parsing."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import NoReturn

_ID_PATTERN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


class InputError(ValueError):
    """A user-repairable manifest or command input error."""

    def __init__(self, message: str, repair: str) -> None:
        super().__init__(message)
        self.repair = repair


@dataclass(frozen=True, slots=True)
class Surface:
    id: str
    label: str


@dataclass(frozen=True, slots=True)
class Leaf:
    id: str
    recto: Surface
    verso: Surface


@dataclass(frozen=True, slots=True)
class ExtraCapture:
    id: str
    after_surface: str
    label: str


@dataclass(frozen=True, slots=True)
class Manifest:
    schema_version: int
    volume_id: str
    title: str
    leaves: tuple[Leaf, ...]
    extra_captures: tuple[ExtraCapture, ...]


def _fail(message: str, repair: str) -> NoReturn:
    raise InputError(message, repair)


def _object(value: object, location: str) -> dict[str, object]:
    if not isinstance(value, dict) or not all(isinstance(key, str) for key in value):
        _fail(f"{location} must be a JSON object", f"Replace {location} with a JSON object.")
    return value


def _keys(
    value: dict[str, object],
    *,
    location: str,
    required: set[str],
    optional: set[str] | None = None,
) -> None:
    optional = optional or set()
    unknown = sorted(value.keys() - required - optional)
    if unknown:
        _fail(
            f"unknown key '{unknown[0]}' in {location}",
            f"Remove or correct '{unknown[0]}'; supported keys are documented in docs/spec.md.",
        )
    missing = sorted(required - value.keys())
    if missing:
        _fail(
            f"missing key '{missing[0]}' in {location}",
            f"Add the required '{missing[0]}' value to {location}.",
        )


def _text(value: object, location: str) -> str:
    if not isinstance(value, str) or not value.strip():
        _fail(f"{location} must be a non-empty string", f"Set {location} to a non-empty string.")
    return value


def _identifier(value: object, location: str) -> str:
    identifier = _text(value, location)
    if _ID_PATTERN.fullmatch(identifier) is None:
        _fail(
            f"{location} must use lowercase letters, digits, and single hyphens",
            f"Change {location} to a value such as 'leaf-001'.",
        )
    return identifier


def _surface(value: object, location: str) -> Surface:
    data = _object(value, location)
    _keys(data, location=location, required={"id", "label"})
    return Surface(
        id=_identifier(data["id"], f"{location}.id"),
        label=_text(data["label"], f"{location}.label"),
    )


def _manifest(data: object) -> Manifest:
    root = _object(data, "manifest")
    _keys(
        root,
        location="manifest",
        required={"schema_version", "volume_id", "title", "leaves"},
        optional={"extra_captures"},
    )
    if type(root["schema_version"]) is not int or root["schema_version"] != 1:
        _fail("schema_version must be 1", "Set schema_version to 1 for this RectoReady release.")
    leaves_data = root["leaves"]
    if not isinstance(leaves_data, list) or not leaves_data:
        _fail("manifest must contain at least one leaf", "Add one or more objects to leaves.")

    leaves: list[Leaf] = []
    leaf_ids: set[str] = set()
    surface_ids: set[str] = set()
    for index, value in enumerate(leaves_data):
        location = f"leaves[{index}]"
        leaf_data = _object(value, location)
        _keys(leaf_data, location=location, required={"id", "recto", "verso"})
        leaf_id = _identifier(leaf_data["id"], f"{location}.id")
        if leaf_id in leaf_ids:
            _fail(f"duplicate leaf id '{leaf_id}'", "Give every physical leaf a unique id.")
        leaf_ids.add(leaf_id)
        recto = _surface(leaf_data["recto"], f"{location}.recto")
        verso = _surface(leaf_data["verso"], f"{location}.verso")
        for surface in (recto, verso):
            if surface.id in surface_ids:
                _fail(
                    f"duplicate surface id '{surface.id}'",
                    "Give every recto and verso surface a unique id.",
                )
            surface_ids.add(surface.id)
        leaves.append(Leaf(id=leaf_id, recto=recto, verso=verso))

    extras_data = root.get("extra_captures", [])
    if not isinstance(extras_data, list):
        _fail("extra_captures must be a JSON array", "Use [] when no extra captures are needed.")
    extras: list[ExtraCapture] = []
    extra_ids: set[str] = set()
    for index, value in enumerate(extras_data):
        location = f"extra_captures[{index}]"
        extra_data = _object(value, location)
        _keys(extra_data, location=location, required={"id", "after_surface", "label"})
        extra_id = _identifier(extra_data["id"], f"{location}.id")
        if extra_id in extra_ids:
            _fail(
                f"duplicate extra capture id '{extra_id}'",
                "Give every extra capture a unique id.",
            )
        after_surface = _identifier(extra_data["after_surface"], f"{location}.after_surface")
        if after_surface not in surface_ids:
            _fail(
                f"extra capture '{extra_id}' references unknown surface '{after_surface}'",
                "Use a recto or verso surface id declared in leaves.",
            )
        extra_ids.add(extra_id)
        extras.append(
            ExtraCapture(
                id=extra_id,
                after_surface=after_surface,
                label=_text(extra_data["label"], f"{location}.label"),
            )
        )

    return Manifest(
        schema_version=1,
        volume_id=_identifier(root["volume_id"], "volume_id"),
        title=_text(root["title"], "title"),
        leaves=tuple(leaves),
        extra_captures=tuple(extras),
    )


def load_manifest(path: Path) -> Manifest:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        _fail(
            f"invalid JSON in '{path.name}' at line {error.lineno}",
            "Save the manifest as valid UTF-8 JSON, then run the command again.",
        )
    except OSError as error:
        _fail(
            f"cannot read manifest '{path.name}': {error.strerror or error}",
            "Check that the file exists and is readable.",
        )
    return _manifest(data)


def manifest_as_dict(manifest: Manifest) -> dict[str, object]:
    return {
        "schema_version": manifest.schema_version,
        "volume_id": manifest.volume_id,
        "title": manifest.title,
        "leaves": [
            {
                "id": leaf.id,
                "recto": {"id": leaf.recto.id, "label": leaf.recto.label},
                "verso": {"id": leaf.verso.id, "label": leaf.verso.label},
            }
            for leaf in manifest.leaves
        ],
        "extra_captures": [
            {
                "id": extra.id,
                "after_surface": extra.after_surface,
                "label": extra.label,
            }
            for extra in manifest.extra_captures
        ],
    }


def initialize_manifest(path: Path, *, volume_id: str, leaf_count: int) -> None:
    volume_id = _identifier(volume_id, "volume_id")
    if leaf_count <= 0:
        _fail("leaf count must be a positive integer", "Pass --leaves with a value of 1 or more.")
    if path.exists():
        _fail(f"output file '{path.name}' already exists", "Choose a new --output path.")

    leaves = tuple(
        Leaf(
            id=f"leaf-{number:03d}",
            recto=Surface(id=f"leaf-{number:03d}-r", label=f"leaf {number:03d} recto"),
            verso=Surface(id=f"leaf-{number:03d}-v", label=f"leaf {number:03d} verso"),
        )
        for number in range(1, leaf_count + 1)
    )
    manifest = Manifest(
        schema_version=1,
        volume_id=volume_id,
        title=volume_id,
        leaves=leaves,
        extra_captures=(),
    )
    try:
        path.write_text(
            json.dumps(manifest_as_dict(manifest), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    except OSError as error:
        _fail(
            f"cannot write manifest '{path.name}': {error.strerror or error}",
            "Choose a writable --output path whose parent directory exists.",
        )
