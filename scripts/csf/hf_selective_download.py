#!/usr/bin/env python3
"""Selective Hugging Face downloads for S3 frozen weights (T-031)."""

from __future__ import annotations

import argparse
import os
from pathlib import Path

from huggingface_hub import snapshot_download

S3_MIRAGE_FILES = (
    "effnet_encoder.safetensors",
    "previewer.safetensors",
    "stage_c_bf16.safetensors",
    "imagenet64-iter-1600000-model-ema.th",
    "mid_length_captions_73K.npy",
)

S3_MINDEYE_FILES = ("coco_images_224_float16.hdf5",)

CLIP_REPOS = (
    "openai/clip-vit-large-patch14",
    "laion/CLIP-ViT-bigG-14-laion2B-39B-b160k",
)

CLIP_ALLOW_PATTERNS = (
    "*.json",
    "*.txt",
    "*.safetensors",
    "tokenizer*",
    "*.model",
    "merges.txt",
    "vocab.json",
)

PROFILE_NAMES = ("s3_mirage", "s3_mindeye", "s3_clip")


def _data_root() -> Path:
    return Path(
        os.environ.get(
            "MIRAGE_ABLATION_DATA_ROOT",
            Path.home() / "scratch/comp30030-mirage-ablation/data",
        )
    )


def _frozen_root() -> Path:
    return _data_root() / "frozen_weights"


def run_s3_mirage(dest: Path) -> str:
    dest.mkdir(parents=True, exist_ok=True)
    return snapshot_download(
        repo_id="reesekneeland/MIRAGE",
        repo_type="dataset",
        allow_patterns=list(S3_MIRAGE_FILES),
        local_dir=str(dest),
        local_dir_use_symlinks=False,
    )


def run_s3_mindeye(dest: Path) -> str:
    dest.mkdir(parents=True, exist_ok=True)
    return snapshot_download(
        repo_id="pscotti/mindeyev2",
        repo_type="dataset",
        allow_patterns=list(S3_MINDEYE_FILES),
        local_dir=str(dest),
        local_dir_use_symlinks=False,
    )


def run_s3_clip(hub_cache: Path) -> list[str]:
    hub_cache.mkdir(parents=True, exist_ok=True)
    prev_cache = os.environ.get("HF_HUB_CACHE")
    os.environ["HF_HUB_CACHE"] = str(hub_cache)
    paths: list[str] = []
    try:
        for repo_id in CLIP_REPOS:
            path = snapshot_download(
                repo_id=repo_id,
                repo_type="model",
                allow_patterns=list(CLIP_ALLOW_PATTERNS),
            )
            paths.append(path)
            print(f"cached {repo_id} -> {path}")
    finally:
        if prev_cache is None:
            os.environ.pop("HF_HUB_CACHE", None)
        else:
            os.environ["HF_HUB_CACHE"] = prev_cache
    return paths


def verify_clip_offline(hub_cache: Path) -> None:
    """CPU probe: load CLIP tokenizer + config from cache only (T-031 acceptance)."""
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["HF_HUB_CACHE"] = str(hub_cache)
    if "HF_HOME" in os.environ:
        raise RuntimeError("HF_HOME must not be redirected for T-031 (token stays in ~/.cache)")
    from transformers import AutoConfig, AutoTokenizer

    for repo_id in CLIP_REPOS:
        AutoConfig.from_pretrained(repo_id, local_files_only=True)
        AutoTokenizer.from_pretrained(repo_id, local_files_only=True)
        print(f"offline probe OK: {repo_id}")


def main() -> int:
    parser = argparse.ArgumentParser(description="T-031 selective HF frozen-weight sync")
    parser.add_argument(
        "--profiles",
        nargs="+",
        choices=PROFILE_NAMES,
        default=list(PROFILE_NAMES),
        help="Download profiles (default: all)",
    )
    parser.add_argument(
        "--frozen-root",
        type=Path,
        default=None,
        help="Override frozen_weights root (default: $MIRAGE_ABLATION_DATA_ROOT/frozen_weights)",
    )
    parser.add_argument(
        "--verify-offline-clip",
        action="store_true",
        help="After s3_clip, verify HF_HUB_OFFLINE loads both CLIP repos from cache",
    )
    parser.add_argument(
        "--skip-download",
        action="store_true",
        help="Skip Hub snapshot downloads; run selected profiles' post-steps only (e.g. retry probe/manifest after cache populated)",
    )
    args = parser.parse_args()

    root = args.frozen_root or _frozen_root()
    hub_cache = root / "hf_hub_cache"

    if args.skip_download:
        print("skip-download: using artefacts already on scratch")

    if not args.skip_download and "s3_mirage" in args.profiles:
        path = run_s3_mirage(root / "mirage_hf")
        print(f"s3_mirage -> {path}")

    if not args.skip_download and "s3_mindeye" in args.profiles:
        path = run_s3_mindeye(root / "mindeyev2")
        print(f"s3_mindeye -> {path}")

    if not args.skip_download and "s3_clip" in args.profiles:
        run_s3_clip(hub_cache)

    if args.verify_offline_clip:
        if "s3_clip" not in args.profiles:
            print("note: --verify-offline-clip without s3_clip; probing existing cache")
        verify_clip_offline(hub_cache)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())