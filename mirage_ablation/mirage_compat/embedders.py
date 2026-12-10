"""Upstream MIRAGE embedders without modification (T-032)."""

from __future__ import annotations

import os
import sys
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from mirage_ablation.config.paths import frozen_weights_dir
from mirage_ablation.targets.image_io import pil_from_hdf5_nsd_row
from mirage_ablation.mirage_compat.submodules import (
    ensure_stable_cascade_symlink,
    mirage_src_dir,
)


class MirageEmbedders:
    """Wrap ``SC_Reconstructor`` and ``VDVAE`` from pinned MIRAGE ``src/``."""

    VDVAE_SEED_POLICY = "torch.manual_seed(42) before each image (C10)"

    def __init__(self, cache_dir: Path | str | None = None, device: str = "cuda:0") -> None:
        self.device = device
        self.cache_dir = Path(cache_dir or (frozen_weights_dir() / "mirage_hf"))
        if not self.cache_dir.is_dir():
            raise FileNotFoundError(f"MIRAGE HF weights dir missing: {self.cache_dir}")

        ensure_stable_cascade_symlink()
        self._mirage_src = mirage_src_dir()
        if not self._mirage_src.is_dir():
            raise FileNotFoundError(f"MIRAGE src missing: {self._mirage_src}")

        self._sc: Any = None
        self._vdvae: Any = None
        self.determinism: dict[str, bool] = {}
        self._load_models()

    @contextmanager
    def _mirage_cwd(self):
        prev = Path.cwd()
        os.chdir(self._mirage_src)
        src = str(self._mirage_src)
        added: list[str] = []
        for entry in (src, str(self._mirage_src / "StableCascade")):
            if entry not in sys.path:
                sys.path.insert(0, entry)
                added.append(entry)
        try:
            yield
        finally:
            os.chdir(prev)
            for entry in added:
                if entry in sys.path:
                    sys.path.remove(entry)

    def _load_models(self) -> None:
        import torch  # noqa: F401 — GPU stack required at runtime

        with self._mirage_cwd():
            from sc_reconstructor import SC_Reconstructor  # noqa: WPS433
            from vdvae import VDVAE  # noqa: WPS433

            self._sc = SC_Reconstructor(
                device=self.device,
                cache_dir=str(self.cache_dir) + "/",
                embedder_only=True,
                compile_models=False,
            )
            self._vdvae = VDVAE(device=self.device, cache_dir=str(self.cache_dir))
        self._assert_frozen()

    def _assert_frozen(self) -> None:
        import torch

        modules: list[torch.nn.Module] = []
        if hasattr(self._sc, "models"):
            for name in ("generator", "image_model", "text_model"):
                mod = getattr(self._sc.models, name, None)
                if isinstance(mod, torch.nn.Module):
                    modules.append(mod)
        if hasattr(self._vdvae, "ema_vae") and isinstance(
            self._vdvae.ema_vae, torch.nn.Module
        ):
            modules.append(self._vdvae.ema_vae)
        for mod in modules:
            mod.eval()
            for p in mod.parameters():
                if p.requires_grad:
                    raise RuntimeError("embedder parameters must have requires_grad=False")

    @staticmethod
    def _pil_list(pil_list: list[Image.Image]) -> list[Image.Image]:
        if not pil_list:
            raise ValueError("empty image batch")
        return pil_list

    def image_cls(self, pil_list: list[Image.Image]) -> np.ndarray:
        import torch

        pil_list = self._pil_list(pil_list)
        with torch.no_grad(), self._mirage_cwd():
            out = self._sc.embed_image(pil_list)
        arr = out.squeeze(1).detach().float().cpu().numpy()
        return np.asarray(arr, dtype=np.float32)

    def retrieval_hidden(self, pil_list: list[Image.Image]) -> np.ndarray:
        import torch

        pil_list = self._pil_list(pil_list)
        with torch.no_grad(), self._mirage_cwd():
            out = self._sc.embed_image(pil_list, hidden=True)
        # Normalize in float32 so CPU outputs are unit-norm within test tolerance (T-032).
        out = torch.nn.functional.normalize(out.detach().float(), p=2, dim=2)
        return out.cpu().numpy().astype(np.float32)

    def text(self, captions: list[str]) -> np.ndarray:
        import torch

        if not captions:
            raise ValueError("empty caption batch")
        with torch.no_grad(), self._mirage_cwd():
            out = self._sc.embed_text(captions)
        return out.detach().float().cpu().numpy().astype(np.float32)

    def vdvae(self, pil: Image.Image) -> np.ndarray:
        import torch

        torch.manual_seed(42)
        with torch.no_grad(), self._mirage_cwd():
            out = self._vdvae.embed_latent(pil)
        flat = out.reshape(-1).detach().float().cpu().numpy()
        return np.asarray(flat, dtype=np.float32)

    def probe_determinism(self, pil: Image.Image, caption: str) -> dict[str, bool]:
        """Encode twice per head; record bit-identical outputs under seed policy."""
        a_cls = self.image_cls([pil])[0]
        b_cls = self.image_cls([pil])[0]
        a_ret = self.retrieval_hidden([pil])[0]
        b_ret = self.retrieval_hidden([pil])[0]
        a_txt = self.text([caption])[0]
        b_txt = self.text([caption])[0]
        a_vae = self.vdvae(pil)
        b_vae = self.vdvae(pil)
        self.determinism = {
            "image_cls": np.array_equal(a_cls, b_cls),
            "retrieval_hidden": np.array_equal(a_ret, b_ret),
            "text": np.array_equal(a_txt, b_txt),
            "vdvae": np.array_equal(a_vae, b_vae),
        }
        return dict(self.determinism)

    @staticmethod
    def tensor_from_hdf5_row(images_ds: Any, nsd_id: int) -> Image.Image:
        return pil_from_hdf5_nsd_row(images_ds, nsd_id)