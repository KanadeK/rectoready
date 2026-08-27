from __future__ import annotations

from rectoready.model import ExtraCapture, Leaf, Manifest, Surface


def manifest_with_leaves(count: int, *, extras: tuple[ExtraCapture, ...] = ()) -> Manifest:
    leaves = tuple(
        Leaf(
            id=f"leaf-{number}",
            recto=Surface(id=f"leaf-{number}-r", label=f"page {number * 2 - 1}"),
            verso=Surface(id=f"leaf-{number}-v", label=f"page {number * 2}"),
        )
        for number in range(1, count + 1)
    )
    return Manifest(
        schema_version=1,
        volume_id="field-notes",
        title="Field Notes",
        leaves=leaves,
        extra_captures=extras,
    )


def shot_shape(shot: object) -> tuple[object, ...]:
    from rectoready.planner import Shot

    assert isinstance(shot, Shot)
    return (
        shot.id,
        shot.kind,
        tuple((item.id, item.label, item.position) for item in shot.items),
    )


def test_one_leaf_compiles_to_two_single_shots() -> None:
    from rectoready.planner import compile_shots

    shots = compile_shots(manifest_with_leaves(1))

    assert tuple(shot_shape(shot) for shot in shots) == (
        ("shot-0001", "single", (("leaf-1-r", "page 1", "center"),)),
        ("shot-0002", "single", (("leaf-1-v", "page 2", "center"),)),
    )


def test_adjacent_leaves_form_an_ltr_spread() -> None:
    from rectoready.planner import compile_shots

    shots = compile_shots(manifest_with_leaves(3))

    assert tuple(shot_shape(shot) for shot in shots) == (
        ("shot-0001", "single", (("leaf-1-r", "page 1", "center"),)),
        (
            "shot-0002",
            "spread",
            (("leaf-1-v", "page 2", "left"), ("leaf-2-r", "page 3", "right")),
        ),
        (
            "shot-0003",
            "spread",
            (("leaf-2-v", "page 4", "left"), ("leaf-3-r", "page 5", "right")),
        ),
        ("shot-0004", "single", (("leaf-3-v", "page 6", "center"),)),
    )


def test_extra_captures_follow_the_referenced_physical_shot_in_manifest_order() -> None:
    from rectoready.planner import compile_shots

    extras = (
        ExtraCapture(id="map-open", after_surface="leaf-1-v", label="map fully open"),
        ExtraCapture(id="ruler", after_surface="leaf-1-v", label="map with scale ruler"),
    )

    first = compile_shots(manifest_with_leaves(2, extras=extras))
    second = compile_shots(manifest_with_leaves(2, extras=extras))

    assert first == second
    assert tuple(shot_shape(shot) for shot in first) == (
        ("shot-0001", "single", (("leaf-1-r", "page 1", "center"),)),
        (
            "shot-0002",
            "spread",
            (("leaf-1-v", "page 2", "left"), ("leaf-2-r", "page 3", "right")),
        ),
        ("shot-0003", "extra", (("map-open", "map fully open", "center"),)),
        ("shot-0004", "extra", (("ruler", "map with scale ruler", "center"),)),
        ("shot-0005", "single", (("leaf-2-v", "page 4", "center"),)),
    )
