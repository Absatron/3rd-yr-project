"""MIRAGE upstream embedder wrappers (Track B S3)."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from mirage_ablation.mirage_compat.embedders import MirageEmbedders

__all__ = ["MirageEmbedders"]


def __getattr__(name: str):
    if name == "MirageEmbedders":
        from mirage_ablation.mirage_compat.embedders import MirageEmbedders

        return MirageEmbedders
    raise AttributeError(name)