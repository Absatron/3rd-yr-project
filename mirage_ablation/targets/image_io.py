"""Image tensor → PIL without importing embedders (CPU test friendly)."""

from __future__ import annotations

from typing import Any

import numpy as np
from PIL import Image


def pil_from_hdf5_nsd_row(images_ds: Any, nsd_id: int) -> Image.Image:
    """Match MIRAGE ``Train.ipynb``: ``torch.from_numpy(images[idx])`` → PIL."""
    import torch
    from torchvision import transforms

    row = np.asarray(images_ds[int(nsd_id)])
    tensor = torch.from_numpy(row)
    return transforms.ToPILImage()(tensor)