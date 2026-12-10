"""T-032 embedder shape / freeze contract (mocked upstream)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("torch")
import torch
import torch.nn as nn
from PIL import Image

from mirage_ablation.mirage_compat.embedders import MirageEmbedders


class _FakeSC:
    class _Models:
        def __init__(self) -> None:
            self.generator = nn.Linear(1, 1)
            self.image_model = nn.Linear(1, 1)
            self.text_model = nn.Linear(1, 1)

    def __init__(self, **_: object) -> None:
        self.models = self._Models()
        for m in (self.models.generator, self.models.image_model, self.models.text_model):
            m.eval()
            for p in m.parameters():
                p.requires_grad = False

    def embed_image(self, images, hidden: bool = False):
        b = len(images)
        if hidden:
            t = torch.randn(b, 257, 1024)
            return torch.nn.functional.normalize(t, dim=2)
        return torch.zeros(b, 1, 768)

    def embed_text(self, captions):
        return torch.zeros(len(captions), 77, 1280)


class _FakeVDVAE:
    ema_vae = nn.Linear(3, 3)

    def embed_latent(self, _pil):
        return torch.arange(91168, dtype=torch.float32)


def _embedder_with_fakes() -> MirageEmbedders:
    emb = MirageEmbedders.__new__(MirageEmbedders)
    emb.device = "cpu"
    emb.cache_dir = Path("/tmp")
    emb._mirage_src = Path(__file__).resolve().parents[2] / "third_party" / "MIRAGE" / "src"
    emb._sc = _FakeSC()
    emb._vdvae = _FakeVDVAE()
    emb._vdvae.ema_vae.eval()
    for p in emb._vdvae.ema_vae.parameters():
        p.requires_grad = False
    emb.determinism = {}
    return emb


def test_shape_contract_and_no_requires_grad():
    emb = _embedder_with_fakes()
    pil = Image.new("RGB", (224, 224))
    cls = emb.image_cls([pil, pil])
    assert cls.shape == (2, 768)
    assert cls.dtype == np.float32

    ret = emb.retrieval_hidden([pil])
    assert ret.shape == (1, 257, 1024)
    norms = np.linalg.norm(ret[0], axis=1)
    np.testing.assert_allclose(norms, 1.0, rtol=1e-5, atol=1e-5)

    txt = emb.text(["hello", "world"])
    assert txt.shape == (2, 77, 1280)

    vae = emb.vdvae(pil)
    assert vae.shape == (91168,)

    det = emb.probe_determinism(pil, "caption")
    assert set(det) == {"image_cls", "retrieval_hidden", "text", "vdvae"}


def test_requires_grad_raises():
    emb = _embedder_with_fakes()
    emb._sc.models.generator.weight.requires_grad = True
    with pytest.raises(RuntimeError, match="requires_grad"):
        emb._assert_frozen()