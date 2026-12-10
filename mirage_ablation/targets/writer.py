"""HDF5 target writers with resume checkpoints (T-034)."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

import h5py
import numpy as np
import pandas as pd

from mirage_ablation.config.paths import frozen_weights_dir
from mirage_ablation.targets.heads import HEAD_SPECS, head_shape, validate_array_shape
from mirage_ablation.targets.image_io import pil_from_hdf5_nsd_row


class EmbedderPort(Protocol):
    def image_cls(self, pil_list: list) -> np.ndarray: ...
    def retrieval_hidden(self, pil_list: list) -> np.ndarray: ...
    def text(self, captions: list[str]) -> np.ndarray: ...
    def vdvae(self, pil) -> np.ndarray: ...


CLIP_BATCH = 50
VDVAE_BATCH = 1


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def h5_chunks(head: str, n_rows: int) -> tuple[int, ...]:
    if head == "retrieval_hidden":
        return (1, 257, 1024)
    if head == "text":
        return (min(64, max(1, n_rows)), 77, 1280)
    dim = int(np.prod(head_shape(head)))
    return (min(64, max(1, n_rows)), dim)


def h5_shape(head: str, n_rows: int) -> tuple[int, ...]:
    return (n_rows, *head_shape(head))


def head_path(root: Path, head: str) -> Path:
    return root / f"{head}.h5"


@dataclass
class WriteResult:
    rows_done: int
    nan_count: int
    file_sha256: str


def open_or_create_h5(
    path: Path,
    head: str,
    n_rows: int,
    attrs: dict[str, Any],
    *,
    resume: bool,
) -> tuple[h5py.File, h5py.Dataset, int]:
    shape = h5_shape(head, n_rows)
    chunks = h5_chunks(head, n_rows)
    if path.is_file() and resume:
        f = h5py.File(path, "a")
        ds = f["targets"]
        rows_done = int(f.attrs.get("rows_done", 0))
        return f, ds, rows_done
    if path.is_file() and not resume:
        raise FileExistsError(f"refusing to overwrite {path} (use --resume)")
    path.parent.mkdir(parents=True, exist_ok=True)
    f = h5py.File(path, "w")
    ds = f.create_dataset("targets", shape=shape, dtype=np.float32, chunks=chunks)
    for k, v in attrs.items():
        f.attrs[k] = v
    f.attrs["rows_done"] = 0
    return f, ds, 0


def write_head_batch(
    ds: h5py.Dataset,
    head: str,
    start: int,
    arrays: list[np.ndarray],
) -> None:
    stack = np.stack(arrays, axis=0).astype(np.float32, copy=False)
    for i, arr in enumerate(arrays):
        validate_array_shape(head, arr)
    end = start + stack.shape[0]
    ds[start:end] = stack


def count_nan_h5(path: Path) -> int:
    with h5py.File(path, "r") as f:
        data = f["targets"][...]
    return int(np.isnan(data).sum())


def count_nan_h5_chunked(path: Path, *, row_chunk: int = 8) -> int:
    total = 0
    with h5py.File(path, "r") as f:
        ds = f["targets"]
        n_rows = int(ds.shape[0])
        for start in range(0, n_rows, row_chunk):
            end = min(start + row_chunk, n_rows)
            total += int(np.isnan(ds[start:end]).sum())
    return total


def finalize_complete_head(
    *,
    head: str,
    root: Path,
    n_rows: int,
    resume: bool,
) -> WriteResult | None:
    """When resume and HDF5 already has rows_done == n_rows, return checksums without encoding."""
    path = head_path(root, head)
    if not (resume and path.is_file()):
        return None
    with h5py.File(path, "r") as f:
        rows_done = int(f.attrs.get("rows_done", 0))
    if rows_done != n_rows:
        return None
    return WriteResult(
        rows_done=rows_done,
        nan_count=count_nan_h5_chunked(path),
        file_sha256=_sha256_file(path),
    )


def run_head_encode(
    *,
    head: str,
    index: pd.DataFrame,
    root: Path,
    embedder: EmbedderPort,
    images_ds: Any,
    captions: np.ndarray,
    attrs: dict[str, Any],
    resume: bool,
    limit: int | None,
    fail_after_rows: int | None = None,
) -> WriteResult:
    n_rows = len(index) if limit is None else min(limit, len(index))
    work = index.iloc[:n_rows].reset_index(drop=True)
    path = head_path(root, head)
    hf, ds, rows_done = open_or_create_h5(path, head, n_rows, attrs, resume=resume)

    try:
        while rows_done < n_rows:
            if head == "text":
                batch_n = CLIP_BATCH
            elif head == "vdvae":
                batch_n = VDVAE_BATCH
            else:
                batch_n = CLIP_BATCH
            end = min(rows_done + batch_n, n_rows)
            batch_idx = list(range(rows_done, end))
            if head == "text":
                caps = [str(captions[int(work.loc[i, "nsd_id"])]) for i in batch_idx]
                out = embedder.text(caps)
                arrs = [out[j] for j in range(len(batch_idx))]
            else:
                pil_list = [
                    pil_from_hdf5_nsd_row(images_ds, int(work.loc[i, "nsd_id"]))
                    for i in batch_idx
                ]
                if head == "image_cls":
                    vecs = embedder.image_cls(pil_list)
                    arrs = [vecs[j] for j in range(len(batch_idx))]
                elif head == "retrieval_hidden":
                    vecs = embedder.retrieval_hidden(pil_list)
                    arrs = [vecs[j] for j in range(len(batch_idx))]
                elif head == "vdvae":
                    arrs = [embedder.vdvae(pil_list[0])]
                else:
                    raise ValueError(head)
            write_head_batch(ds, head, rows_done, arrs)
            rows_done = end
            hf.attrs["rows_done"] = rows_done
            if fail_after_rows is not None and rows_done >= fail_after_rows:
                raise RuntimeError("injected failure for resume test")
    finally:
        hf.close()

    sha = _sha256_file(path)
    return WriteResult(rows_done=rows_done, nan_count=count_nan_h5(path), file_sha256=sha)


def build_h5_attrs(
    *,
    head: str,
    git_commit: str | None,
    mirage_commit: str | None,
    stablecascade_commit: str | None,
    weights_sha: dict[str, str],
    caption_sha: str | None,
    image_sha: str | None,
    vdvae_seed_policy: str,
) -> dict[str, Any]:
    base: dict[str, Any] = {
        "encoder_id": head,
        "compute_dtype": "bfloat16",
        "git_commit": git_commit or "",
        "mirage_commit": mirage_commit or "",
        "stablecascade_commit": stablecascade_commit or "",
        "vdvae_seed_policy": vdvae_seed_policy,
        "weights_sha256": json.dumps(weights_sha),
    }
    if head == "text":
        base["caption_file"] = "mid_length_captions_73K.npy"
        base["caption_sha256"] = caption_sha or ""
    else:
        base["image_source"] = "coco_images_224_float16.hdf5"
        base["image_sha256"] = image_sha or ""
    return base


def load_captions() -> np.ndarray:
    path = frozen_weights_dir() / "mirage_hf" / "mid_length_captions_73K.npy"
    if not path.is_file():
        raise FileNotFoundError(path)
    return np.load(path, allow_pickle=True)


def write_targets_meta(
    root: Path,
    *,
    index_n: int,
    head_shas: dict[str, str],
    exceptions: list[dict[str, Any]],
    determinism: dict[str, bool] | None,
) -> Path:
    path = root / "targets_meta.json"
    meta: dict[str, Any] = {}
    if path.is_file():
        meta = json.loads(path.read_text())
    heads_block = meta.get("heads") or {}
    for h, sha in head_shas.items():
        heads_block[h] = {"shape": list(HEAD_SPECS[h]), "sha256": sha}
    meta.update(
        {
            "N": index_n,
            "heads": heads_block,
            "imagery_exceptions": exceptions,
        }
    )
    if determinism:
        det = meta.get("determinism") or {}
        det.update(determinism)
        meta["determinism"] = det
    path.write_text(json.dumps(meta, indent=2) + "\n")
    return path