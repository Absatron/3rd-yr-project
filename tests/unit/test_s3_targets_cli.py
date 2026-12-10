"""S3 CLI synthetic e2e with mocked embedders (T-034)."""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

import h5py
import numpy as np
import pandas as pd
import pytest
import yaml
from PIL import Image

from mirage_ablation.config.paths import manifests_dir
from mirage_ablation.targets.cli import main
from mirage_ablation.targets.heads import head_shape


class _MockEmbedder:
    def image_cls(self, pil_list):
        n = len(pil_list)
        return np.zeros((n, *head_shape("image_cls")), dtype=np.float32)

    def retrieval_hidden(self, pil_list):
        n = len(pil_list)
        v = np.ones((n, 257, 1024), dtype=np.float32)
        v /= np.linalg.norm(v, axis=2, keepdims=True)
        return v

    def text(self, captions):
        n = len(captions)
        return np.zeros((n, *head_shape("text")), dtype=np.float32)

    def vdvae(self, _pil):
        return np.zeros(head_shape("vdvae"), dtype=np.float32)


@pytest.fixture
def s3_layout(repo_layout, monkeypatch):
    root = repo_layout
    data = root / "data"
    processed = data / "processed" / "betas" / "subj01"
    processed.mkdir(parents=True)
    trial = pd.DataFrame(
        [
            {
                "subject_id": np.int8(1),
                "session_id": np.int16(1),
                "run_id": np.int8(1),
                "trial_in_session": np.int16(1),
                "global_trial_index": np.int32(0),
                "nsd_id": np.int32(5),
                "coco_image_id": np.int64(50),
                "shared1000": False,
                "rep_index": np.int8(0),
            },
            {
                "subject_id": np.int8(1),
                "session_id": np.int16(1),
                "run_id": np.int8(1),
                "trial_in_session": np.int16(2),
                "global_trial_index": np.int32(1),
                "nsd_id": np.int32(6),
                "coco_image_id": np.int64(60),
                "shared1000": True,
                "rep_index": np.int8(0),
            },
        ]
    )
    trial.to_parquet(processed / "perception_trials.parquet", index=False)
    for subj in range(2, 9):
        d = data / "processed" / "betas" / f"subj{subj:02d}"
        d.mkdir(parents=True)
        trial.assign(subject_id=np.int8(subj)).to_parquet(
            d / "perception_trials.parquet", index=False
        )

    fw = data / "frozen_weights"
    (fw / "mirage_hf").mkdir(parents=True)
    (fw / "mindeyev2").mkdir(parents=True)
    np.save(fw / "mirage_hf" / "mid_length_captions_73K.npy", np.array(["a"] * 10, dtype=object))
    with h5py.File(fw / "mindeyev2" / "coco_images_224_float16.hdf5", "w") as f:
        f.create_dataset("images", data=np.zeros((10, 3, 224, 224), dtype=np.float16))

    manifest_src = Path(__file__).resolve().parents[2] / "manifests"
    for name in ("nsd_imagery_test_manifest_v1.json", "stimulus_overlap_audit.json"):
        shutil.copy(manifest_src / name, root / "manifests" / name)
        digest = hashlib.sha256((root / "manifests" / name).read_bytes()).hexdigest()
        (root / "manifests" / f"{name}.sha256").write_text(f"{digest}  {name}\n")

    reg = yaml.safe_load(
        (Path(__file__).resolve().parents[2] / "runs" / "registry.yaml").read_text()
    )
    reg["provenance"]["manifest_sha256"] = hashlib.sha256(
        (root / "manifests" / "nsd_imagery_test_manifest_v1.json").read_bytes()
    ).hexdigest()
    reg["provenance"]["audit_sha256"] = hashlib.sha256(
        (root / "manifests" / "stimulus_overlap_audit.json").read_bytes()
    ).hexdigest()
    (root / "runs" / "registry.yaml").write_text(yaml.dump(reg))

    monkeypatch.setenv("MIRAGE_ABLATION_DATA_ROOT", str(data))
    monkeypatch.setenv("MIRAGE_ABLATION_REPO", str(root))
    monkeypatch.setenv("MIRAGE_ABLATION_RUNS_ROOT", str(root / "runs"))

    import mirage_ablation.mirage_compat.embedders as emb_mod

    monkeypatch.setattr(emb_mod, "MirageEmbedders", lambda **_: _MockEmbedder())
    monkeypatch.setattr(
        "mirage_ablation.targets.writer.pil_from_hdf5_nsd_row",
        lambda _ds, _i: Image.new("RGB", (224, 224)),
    )
    return root


def test_s3_requires_train_only(s3_layout):
    code = main(["--stage", "S3"])
    assert code == 2


def test_s3_smoke_all_heads(s3_layout):
    code = main(
        [
            "--stage",
            "S3",
            "--train-only",
            "--all-heads",
            "--limit",
            "1",
            "--manifest",
            str(s3_layout / "manifests" / "nsd_imagery_test_manifest_v1.json"),
        ]
    )
    assert code == 0
    troot = s3_layout / "data" / "processed" / "_smoke" / "targets"
    for head in ("image_cls", "text", "retrieval_hidden", "vdvae"):
        assert (troot / f"{head}.h5").is_file()
    assert (troot / "targets_meta.json").is_file()


def test_s3_resume_finalize_skips_embedder(s3_layout, tmp_path, monkeypatch):
    """Complete HDF5 on --resume should finalize without MirageEmbedders (OOM-safe path)."""
    troot = s3_layout / "data" / "processed" / "_smoke" / "targets"
    troot.mkdir(parents=True, exist_ok=True)
    n = 2
    shape = (n, *head_shape("image_cls"))
    h5_path = troot / "image_cls.h5"
    with h5py.File(h5_path, "w") as f:
        f.create_dataset("targets", data=np.zeros(shape, dtype=np.float32))
        f.attrs["rows_done"] = n

    import mirage_ablation.mirage_compat.embedders as emb_mod

    def _boom(**_kwargs):
        raise AssertionError("MirageEmbedders must not load when head is complete")

    monkeypatch.setattr(emb_mod, "MirageEmbedders", _boom)
    code = main(
        [
            "--stage",
            "S3",
            "--train-only",
            "--head",
            "image_cls",
            "--resume",
            "--limit",
            "2",
            "--manifest",
            str(s3_layout / "manifests" / "nsd_imagery_test_manifest_v1.json"),
        ]
    )
    assert code == 0
    meta = json.loads((troot / "targets_meta.json").read_text())
    assert "image_cls" in meta["heads"]


def test_writer_resume_matches_uninterrupted(s3_layout, tmp_path, monkeypatch):
    from PIL import Image

    monkeypatch.setattr(
        "mirage_ablation.targets.writer.pil_from_hdf5_nsd_row",
        lambda _ds, _i: Image.new("RGB", (224, 224)),
    )
    import pandas as pd
    from mirage_ablation.targets.writer import head_path, run_head_encode

    index = pd.DataFrame(
        [
            {
                "row": 0,
                "nsd_id": np.int32(5),
                "coco_image_id": np.int64(50),
            },
            {
                "row": 1,
                "nsd_id": np.int32(7),
                "coco_image_id": np.int64(70),
            },
        ]
    )
    coco = s3_layout / "data/frozen_weights/mindeyev2/coco_images_224_float16.hdf5"
    captions = np.load(
        s3_layout / "data/frozen_weights/mirage_hf/mid_length_captions_73K.npy",
        allow_pickle=True,
    )
    emb = _MockEmbedder()
    attrs = {"encoder_id": "image_cls"}
    root_a = tmp_path / "a"
    root_b = tmp_path / "b"
    with h5py.File(coco, "r") as f:
        ds = f["images"]
        run_head_encode(
            head="vdvae",
            index=index,
            root=root_a,
            embedder=emb,
            images_ds=ds,
            captions=captions,
            attrs=attrs,
            resume=False,
            limit=None,
        )
        try:
            run_head_encode(
                head="vdvae",
                index=index,
                root=root_b,
                embedder=emb,
                images_ds=ds,
                captions=captions,
                attrs=attrs,
                resume=False,
                limit=None,
                fail_after_rows=1,
            )
        except RuntimeError:
            pass
        run_head_encode(
            head="vdvae",
            index=index,
            root=root_b,
            embedder=emb,
            images_ds=ds,
            captions=captions,
            attrs=attrs,
            resume=True,
            limit=None,
        )
    with h5py.File(head_path(root_a, "vdvae"), "r") as fa, h5py.File(
        head_path(root_b, "vdvae"), "r"
    ) as fb:
        np.testing.assert_array_equal(fa["targets"][...], fb["targets"][...])