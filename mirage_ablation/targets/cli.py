"""S3 targets CLI (T-034)."""

from __future__ import annotations

import argparse
import hashlib
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import h5py
import numpy as np

from mirage_ablation.config.paths import (
    frozen_weights_dir,
    manifests_dir,
    smoke_root,
    targets_dir,
)
from mirage_ablation.config.schema import NsdImageryTestManifest
from mirage_ablation.mirage_compat.submodules import (
    mirage_fork_commit,
    stablecascade_commit,
)
from mirage_ablation.provenance import (
    ManifestHashError,
    git_commit_short,
    make_run_id,
    new_run_record,
    verify_manifest_hashes,
    write_run_record,
)
from mirage_ablation.targets import index as index_mod
from mirage_ablation.targets.heads import ALL_HEADS
from mirage_ablation.targets.image_io import pil_from_hdf5_nsd_row
from mirage_ablation.targets.writer import (
    build_h5_attrs,
    finalize_complete_head,
    load_captions,
    run_head_encode,
    write_targets_meta,
)

HEAD_BY_ARRAY = list(ALL_HEADS)


def _resolve_targets_root(smoke: bool) -> Path:
    if smoke:
        root = smoke_root() / "targets"
    else:
        root = targets_dir()
    root.mkdir(parents=True, exist_ok=True)
    return root


def _weight_sha_map() -> dict[str, str]:
    mapping: dict[str, str] = {}
    root = frozen_weights_dir()
    for rel in (
        "mirage_hf/effnet_encoder.safetensors",
        "mirage_hf/previewer.safetensors",
        "mirage_hf/stage_c_bf16.safetensors",
        "mirage_hf/imagenet64-iter-1600000-model-ema.th",
        "mirage_hf/mid_length_captions_73K.npy",
        "mindeyev2/coco_images_224_float16.hdf5",
    ):
        path = root / rel
        if path.is_file():
            mapping[rel] = hashlib.sha256(path.read_bytes()).hexdigest()
    return mapping


def _load_manifest(path: str | None) -> NsdImageryTestManifest:
    mp = Path(path) if path else manifests_dir() / "nsd_imagery_test_manifest_v1.json"
    return NsdImageryTestManifest.model_validate_json(mp.read_text())


def run_s3(args: argparse.Namespace) -> int:
    smoke = args.limit is not None
    root = _resolve_targets_root(smoke)
    manifest = _load_manifest(args.manifest)
    audit = index_mod.load_overlap_audit()
    trial_tables = index_mod.load_trial_tables_from_s1()
    target_index = index_mod.build_target_index(trial_tables, manifest, audit)
    index_mod.write_target_index(target_index, root / "index.parquet")
    exceptions = index_mod.check_no_imagery_leak(target_index, audit)

    heads: list[str]
    if args.all_heads:
        heads = list(ALL_HEADS)
    elif args.head:
        heads = [args.head]
    else:
        arr = os.environ.get("SLURM_ARRAY_TASK_ID")
        if arr is not None:
            heads = [HEAD_BY_ARRAY[int(arr)]]
        else:
            print("specify --head or --all-heads", file=sys.stderr)
            return 2

    n_expected = args.limit if args.limit is not None else len(target_index)
    finalize_only = args.resume and all(
        finalize_complete_head(head=h, root=root, n_rows=n_expected, resume=True)
        is not None
        for h in heads
    )

    determinism: dict[str, bool] | None = None
    weights_sha = _weight_sha_map()
    wmap = weights_sha
    caption_sha = wmap.get("mirage_hf/mid_length_captions_73K.npy")
    image_sha = wmap.get("mindeyev2/coco_images_224_float16.hdf5")
    git_commit = git_commit_short()

    head_shas: dict[str, str] = {}
    started = datetime.now(timezone.utc)
    run_id = make_run_id("S3", None, extra="train-only")

    if finalize_only:
        for head in heads:
            result = finalize_complete_head(
                head=head, root=root, n_rows=n_expected, resume=True
            )
            assert result is not None
            if result.nan_count:
                print(f"head {head}: NaN count {result.nan_count}", file=sys.stderr)
                return 1
            head_shas[head] = result.file_sha256
    else:
        captions = load_captions()
        coco_path = frozen_weights_dir() / "mindeyev2" / "coco_images_224_float16.hdf5"
        if not coco_path.is_file():
            print(f"missing {coco_path}", file=sys.stderr)
            return 1

        device = args.device or ("cuda:0" if _has_cuda() else "cpu")
        from mirage_ablation.mirage_compat.embedders import MirageEmbedders

        embedder = MirageEmbedders(device=device)

        with h5py.File(coco_path, "r") as img_f:
            images_ds = img_f["images"]
            if args.determinism_probe and len(target_index) > 0:
                row = target_index.iloc[0]
                pil = pil_from_hdf5_nsd_row(images_ds, int(row["nsd_id"]))
                cap = str(captions[int(row["nsd_id"])])
                determinism = embedder.probe_determinism(pil, cap)
            for head in heads:
                done = finalize_complete_head(
                    head=head, root=root, n_rows=n_expected, resume=args.resume
                )
                if done is not None:
                    result = done
                else:
                    attrs = build_h5_attrs(
                        head=head,
                        git_commit=git_commit,
                        mirage_commit=mirage_fork_commit(),
                        stablecascade_commit=stablecascade_commit(),
                        weights_sha=wmap,
                        caption_sha=caption_sha,
                        image_sha=image_sha,
                        vdvae_seed_policy="torch.manual_seed(42) before each image (C10)",
                    )
                    result = run_head_encode(
                        head=head,
                        index=target_index,
                        root=root,
                        embedder=embedder,
                        images_ds=images_ds,
                        captions=captions,
                        attrs=attrs,
                        resume=args.resume,
                        limit=args.limit,
                    )
                if result.rows_done != n_expected:
                    print(
                        f"head {head}: rows_done {result.rows_done} != expected",
                        file=sys.stderr,
                    )
                    return 1
                if result.nan_count:
                    print(f"head {head}: NaN count {result.nan_count}", file=sys.stderr)
                    return 1
                head_shas[head] = result.file_sha256

    write_targets_meta(
        root,
        index_n=len(target_index) if args.limit is None else min(args.limit, len(target_index)),
        head_shas=head_shas,
        exceptions=exceptions,
        determinism=determinism,
    )

    record = new_run_record(run_id=run_id, stage_id="S3", manifest_hashes={})
    record.finished_at = datetime.now(timezone.utc).isoformat()
    record.exit_code = 0
    record.output_paths = [str(root)]
    write_run_record(
        record,
        stage_meta={
            "argv": sys.argv,
            "outputs": [str(root / "targets_meta.json")],
            "duration_seconds": (datetime.now(timezone.utc) - started).total_seconds(),
        },
    )
    print(f"S3 PASS → {root}")
    return 0


def _has_cuda() -> bool:
    try:
        import torch

        return torch.cuda.is_available()
    except ImportError:
        return False


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="mirage_ablation.targets")
    parser.add_argument("--stage", required=True, choices=["S3"])
    parser.add_argument("--train-only", action="store_true")
    parser.add_argument("--manifest", default=None)
    parser.add_argument("--head", choices=list(ALL_HEADS))
    parser.add_argument("--all-heads", action="store_true")
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--device", default=None)
    parser.add_argument("--determinism-probe", action="store_true")

    args = parser.parse_args(argv)
    try:
        verify_manifest_hashes()
    except ManifestHashError as exc:
        print(exc, file=sys.stderr)
        return 1

    if args.stage == "S3":
        if not args.train_only:
            print("S3 requires --train-only", file=sys.stderr)
            return 2
        return run_s3(args)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())