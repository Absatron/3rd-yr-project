"""T-035 head shape specs and store."""

from __future__ import annotations

import numpy as np
import pytest

from mirage_ablation.targets.heads import HEAD_SPECS, validate_array_shape
from mirage_ablation.targets.store import TargetStore
from mirage_ablation.targets.writer import write_head_batch


def test_head_specs():
    assert HEAD_SPECS["image_cls"] == (768,)
    assert HEAD_SPECS["text"] == (77, 1280)
    assert HEAD_SPECS["retrieval_hidden"] == (257, 1024)
    assert HEAD_SPECS["vdvae"] == (91168,)


def test_writer_rejects_bad_shape(tmp_path):
    import h5py

    path = tmp_path / "image_cls.h5"
    with h5py.File(path, "w") as f:
        ds = f.create_dataset("targets", shape=(1, 768), dtype=np.float32)
        with pytest.raises(ValueError, match="expected shape"):
            write_head_batch(ds, "image_cls", 0, [np.zeros(512, dtype=np.float32)])
        ds[0] = np.zeros(768, dtype=np.float32)


def test_store_unit_norm_retrieval(tmp_path):
    import h5py
    import pandas as pd

    root = tmp_path
    idx = pd.DataFrame(
        [
            {
                "row": np.int32(0),
                "nsd_id": np.int32(10),
                "coco_image_id": np.int64(100),
                "seen_by_subjects": [np.int8(1)],
                "in_setting_a_train": True,
                "imagery_overlap": False,
                "imagery_stimulus_id": None,
            }
        ]
    )
    idx.to_parquet(root / "index.parquet", index=False)
    vec = np.random.randn(257, 1024).astype(np.float32)
    vec /= np.linalg.norm(vec, axis=1, keepdims=True)
    with h5py.File(root / "retrieval_hidden.h5", "w") as f:
        f.create_dataset("targets", data=vec[np.newaxis, ...])
    store = TargetStore(root)
    out = store.get("retrieval_hidden", nsd_id=10)
    assert out.shape == (257, 1024)
    assert out.dtype == np.float32
    norms = np.linalg.norm(out, axis=1)
    np.testing.assert_allclose(norms, 1.0, rtol=1e-5, atol=1e-5)
    store.close()