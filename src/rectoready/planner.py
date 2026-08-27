"""Deterministic physical capture planning for valid manifests."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from rectoready.model import Manifest, Surface

ShotKind = Literal["single", "spread", "extra"]
Position = Literal["left", "right", "center"]


@dataclass(frozen=True, slots=True)
class CaptureItem:
    id: str
    label: str
    position: Position


@dataclass(frozen=True, slots=True)
class Shot:
    id: str
    kind: ShotKind
    items: tuple[CaptureItem, ...]


def _surface_item(surface: Surface, position: Position) -> CaptureItem:
    return CaptureItem(id=surface.id, label=surface.label, position=position)


def compile_shots(manifest: Manifest) -> tuple[Shot, ...]:
    """Return the deterministic LTR capture order for a valid manifest."""
    first_leaf = manifest.leaves[0]
    last_leaf = manifest.leaves[-1]
    physical: list[tuple[ShotKind, tuple[CaptureItem, ...]]] = [
        ("single", (_surface_item(first_leaf.recto, "center"),))
    ]
    physical.extend(
        (
            "spread",
            (
                _surface_item(left_leaf.verso, "left"),
                _surface_item(right_leaf.recto, "right"),
            ),
        )
        for left_leaf, right_leaf in zip(manifest.leaves, manifest.leaves[1:], strict=False)
    )
    physical.append(("single", (_surface_item(last_leaf.verso, "center"),)))

    ordered: list[tuple[ShotKind, tuple[CaptureItem, ...]]] = []
    for kind, items in physical:
        ordered.append((kind, items))
        surface_ids = {item.id for item in items}
        ordered.extend(
            (
                "extra",
                (CaptureItem(id=extra.id, label=extra.label, position="center"),),
            )
            for extra in manifest.extra_captures
            if extra.after_surface in surface_ids
        )

    return tuple(
        Shot(id=f"shot-{number:04d}", kind=kind, items=items)
        for number, (kind, items) in enumerate(ordered, start=1)
    )
