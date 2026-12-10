"""Logical target lookup by nsd_id or coco_image_id (T-034)."""

from __future__ import annotations

from pathlib import Path

import h5py
import numpy as np
import pandas as pd

from mirage_ablation.config.paths import targets_dir
from mirage_ablation.targets.heads import head_shape


class TargetStore:
    def __init__(self, root: Path | None = None) -> None:
        self.root = root or targets_dir()
        index_path = self.root / "index.parquet"
        if not index_path.is_file():
            raise FileNotFoundError(f"missing target index {index_path}")
        self.index = pd.read_parquet(index_path)
        self._by_nsd = {
            int(r.nsd_id): int(r.row) for r in self.index.itertuples(index=False)
        }
        self._by_coco = {
            int(r.coco_image_id): int(r.row) for r in self.index.itertuples(index=False)
        }
        self._handles: dict[str, tuple[h5py.File, h5py.Dataset]] = {}

    def _dataset(self, head: str) -> h5py.Dataset:
        if head in self._handles:
            return self._handles[head][1]
        path = self.root / f"{head}.h5"
        if not path.is_file():
            raise FileNotFoundError(path)
        f = h5py.File(path, "r")
        self._handles[head] = (f, f["targets"])
        return self._handles[head][1]

    def resolve_row(self, *, nsd_id: int | None = None, coco_image_id: int | None = None) -> int:
        if nsd_id is not None:
            try:
                return self._by_nsd[int(nsd_id)]
            except KeyError as exc:
                raise KeyError(f"nsd_id {nsd_id} not in target index") from exc
        if coco_image_id is not None:
            try:
                return self._by_coco[int(coco_image_id)]
            except KeyError as exc:
                raise KeyError(f"coco_image_id {coco_image_id} not in target index") from exc
        raise ValueError("provide nsd_id or coco_image_id")

    def get(
        self,
        head: str,
        *,
        nsd_id: int | None = None,
        coco_image_id: int | None = None,
    ) -> np.ndarray:
        row = self.resolve_row(nsd_id=nsd_id, coco_image_id=coco_image_id)
        vec = np.asarray(self._dataset(head)[row], dtype=np.float32)
        expected = head_shape(head)
        if tuple(vec.shape) != expected:
            raise ValueError(f"stored shape {vec.shape} != spec {expected}")
        return vec

    def close(self) -> None:
        for f, _ in self._handles.values():
            f.close()
        self._handles.clear()

    def __enter__(self) -> TargetStore:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()