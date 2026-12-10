"""Frozen S3 head shapes (T-035; imported by S5)."""

from __future__ import annotations

HEAD_SPECS: dict[str, tuple[int, ...]] = {
    "image_cls": (768,),
    "text": (77, 1280),
    "retrieval_hidden": (257, 1024),
    "vdvae": (91168,),
}

ALL_HEADS: tuple[str, ...] = tuple(HEAD_SPECS.keys())


def head_shape(head: str) -> tuple[int, ...]:
    try:
        return HEAD_SPECS[head]
    except KeyError as exc:
        raise ValueError(f"unknown head {head!r}") from exc


def validate_array_shape(head: str, arr) -> None:
    import numpy as np

    expected = head_shape(head)
    got = tuple(np.asarray(arr).shape)
    if got != expected:
        raise ValueError(f"head {head}: expected shape {expected}, got {got}")