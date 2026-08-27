from __future__ import annotations


def test_public_version_is_v010() -> None:
    from rectoready import __version__

    assert __version__ == "0.1.0"
