"""GPU embedder integration on CSF (T-032)."""

from __future__ import annotations

import pytest

h5py = pytest.importorskip("h5py")
np = pytest.importorskip("numpy")
torch = pytest.importorskip("torch")

from mirage_ablation.config.paths import frozen_weights_dir
from mirage_ablation.mirage_compat.embedders import MirageEmbedders
from mirage_ablation.targets.writer import load_captions

pytestmark = [pytest.mark.gpu, pytest.mark.csf_data]


@pytest.fixture(scope="module")
def require_gpu_weights():
    if not torch.cuda.is_available():
        pytest.skip("CUDA not available")
    coco = frozen_weights_dir() / "mindeyev2" / "coco_images_224_float16.hdf5"
    cache = frozen_weights_dir() / "mirage_hf"
    if not coco.is_file() or not cache.is_dir():
        pytest.skip("frozen weights not on MIRAGE_ABLATION_DATA_ROOT")


def test_embedders_four_images(require_gpu_weights):
    captions = load_captions()
    coco_path = frozen_weights_dir() / "mindeyev2" / "coco_images_224_float16.hdf5"
    nsd_ids = [0, 100, 200, 300]
    emb = MirageEmbedders(device="cuda:0")
    with h5py.File(coco_path, "r") as f:
        images = f["images"]
        pil_list = [MirageEmbedders.tensor_from_hdf5_row(images, i) for i in nsd_ids]
    cap_list = [str(captions[i]) for i in nsd_ids]

    cls = emb.image_cls(pil_list)
    assert cls.shape == (4, 768)

    ret = emb.retrieval_hidden(pil_list)
    assert ret.shape == (4, 257, 1024)
    norms = np.linalg.norm(ret, axis=2)
    np.testing.assert_allclose(norms, 1.0, rtol=1e-5, atol=1e-5)

    txt = emb.text(cap_list)
    assert txt.shape == (4, 77, 1280)

    vae = emb.vdvae(pil_list[0])
    assert vae.shape == (91168,)

    det = emb.probe_determinism(pil_list[0], cap_list[0])
    assert "vdvae" in det