"""Materialise scratch data/mirage_dataset for MIRAGE notebooks (Track A gate)."""

from __future__ import annotations

import json
import os
import shutil
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

import h5py
import numpy as np
import torch

from mirage_ablation.config.paths import (
    betas_masked_dir,
    frozen_weights_dir,
    manifests_dir,
    raw_nsd_dir,
    raw_nsd_imagery_dir,
)
from mirage_ablation.config.schema import NsdImageryTestManifest
from mirage_ablation.track_a.acquire_stimuli import ensure_imagery_stimuli_from_hf
from mirage_ablation.track_a.paths import TrackAPaths
from mirage_ablation.track_a.stimulus_pkl3 import (
    load_reference_trials_subject1,
    write_nsdimagery_stimuli_pkl3,
)

# MIRAGE Train.ipynb cache_dir weights (sc_reconstructor / VDVAE — match notebook paths).
TRACK_A_CACHE_WEIGHT_FILES = (
    "effnet_encoder.safetensors",
    "previewer.safetensors",
    "stage_c_bf16.safetensors",
    "imagenet64-iter-1600000-model-ema.th",
)


@dataclass
class MaterialiseReport:
    mirage_root: Path
    subjects: list[int] = field(default_factory=list)
    symlinks: list[str] = field(default_factory=list)
    exports: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    stimuli_acquired: dict[str, str] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return not self.errors


def _symlink_or_copy(src: Path, dest: Path, report: MaterialiseReport) -> None:
    if dest.is_symlink() or dest.exists():
        if dest.is_symlink():
            dest.unlink()
        elif dest.is_file():
            dest.unlink()
        elif dest.is_dir() and not dest.is_symlink():
            return
    dest.parent.mkdir(parents=True, exist_ok=True)
    src = src.resolve()
    if not src.exists():
        report.errors.append(f"missing source for link: {src}")
        return
    os.symlink(src, dest)
    report.symlinks.append(f"{dest} -> {src}")


def _export_perception_betas(
    subject: int,
    dest_h5: Path,
    report: MaterialiseReport,
) -> None:
    src = betas_masked_dir(subject) / "perception_z_setting_a.h5"
    if not src.is_file():
        report.errors.append(f"missing S2 perception z-norm: {src}")
        return
    dest_h5.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest_h5.with_suffix(".hdf5.tmp")
    with h5py.File(src, "r") as fin, h5py.File(tmp, "w") as fout:
        data = fin["betas"][:]
        fout.create_dataset("betas", data=data.astype(np.float32, copy=False))
    tmp.replace(dest_h5)
    report.exports.append(str(dest_h5))


def _export_imagery_pt(subject: int, dest_pt: Path, report: MaterialiseReport) -> None:
    src = betas_masked_dir(subject) / "imagery_z.h5"
    if not src.is_file():
        report.errors.append(f"missing S2 imagery z: {src}")
        return
    with h5py.File(src, "r") as fin:
        tensor = torch.from_numpy(fin["betas"][:].astype(np.float32, copy=False))
    dest_pt.parent.mkdir(parents=True, exist_ok=True)
    torch.save(tensor, dest_pt)
    report.exports.append(str(dest_pt))


def _acquire_stimuli_assets(
    stimuli_dir: Path,
    report: MaterialiseReport,
    *,
    external_stimuli_root: Path | None,
    track_paths: TrackAPaths | None = None,
    skip_hf_download: bool = False,
) -> None:
    targets = {
        "nsdimagery_stimuli.pkl3": stimuli_dir / "nsdimagery_stimuli.pkl3",
        "imagery_stimuli_18.pt": stimuli_dir / "imagery_stimuli_18.pt",
    }
    if external_stimuli_root:
        ext = external_stimuli_root.resolve()
        candidates = [
            ext / "nsddata_stimuli/stimuli/nsdimagery_stimuli.pkl3",
            ext / "nsddata_stimuli/stimuli/imagery_stimuli_18.pt",
            ext / "nsdimagery_stimuli.pkl3",
            ext / "imagery_stimuli_18.pt",
        ]
        for path in candidates:
            if not path.is_file():
                continue
            name = path.name
            dest = targets.get(name)
            if dest and not dest.exists():
                shutil.copy2(path, dest)
                report.stimuli_acquired[name] = f"copied:{path}"

    raw_stimuli = raw_nsd_imagery_dir() / "nsddata_stimuli" / "stimuli"
    if raw_stimuli.is_dir():
        for name in targets:
            src = raw_stimuli / name
            dest = targets[name]
            if src.is_file() and not dest.exists():
                shutil.copy2(src, dest)
                report.stimuli_acquired[name] = f"copied:{src}"

    if skip_hf_download or not track_paths:
        return

    missing_pt = not targets["imagery_stimuli_18.pt"].is_file()
    missing_pkl3 = not targets["nsdimagery_stimuli.pkl3"].is_file()
    if not missing_pt and not missing_pkl3:
        return

    assets = track_paths.stimulus_assets
    hf_report, copied = ensure_imagery_stimuli_from_hf(
        stimuli_dir,
        repo_id=assets.get("repo_id", "reesekneeland/umn-imagery"),
        revision=assets.get("umn_imagery_revision") or None,
        expected_imagery_pt_sha256=assets.get("imagery_stimuli_18_sha256") or None,
    )
    for name, note in copied.items():
        report.stimuli_acquired[name] = note
    if hf_report.downloaded:
        for name, digest in hf_report.sha256.items():
            report.stimuli_acquired[f"{name}_sha256"] = digest
    if hf_report.revision:
        report.stimuli_acquired["umn_imagery_revision"] = hf_report.revision
    for err in hf_report.errors:
        report.errors.append(err)


def materialise_mirage_dataset(
    paths: TrackAPaths,
    *,
    subjects: tuple[int, ...] | None = None,
    external_stimuli_root: Path | None = None,
    skip_stimuli: bool = False,
    skip_hf_stimuli_download: bool = False,
) -> MaterialiseReport:
    gate_subjects = subjects or paths.gate_subjects
    root = paths.mirage_notebook_data_path
    report = MaterialiseReport(mirage_root=root, subjects=list(gate_subjects))
    root.mkdir(parents=True, exist_ok=True)

    nsd_src = raw_nsd_dir()
    stim_csv = nsd_src / "experiments" / "nsd" / "nsd_stim_info_merged.csv"
    if not stim_csv.is_file():
        report.errors.append(f"NSD metadata missing: {stim_csv}")
    else:
        _symlink_or_copy(nsd_src, root / "nsddata", report)

    coco = frozen_weights_dir() / "mindeyev2" / "coco_images_224_float16.hdf5"
    if coco.is_file():
        _symlink_or_copy(coco, root / "coco_images_224_float16.hdf5", report)
    else:
        report.errors.append(f"missing coco_images HDF5: {coco}")

    preproc = root / "preprocessed_data"
    preproc.mkdir(parents=True, exist_ok=True)
    cap_src = frozen_weights_dir() / "mirage_hf" / "mid_length_captions_73K.npy"
    if cap_src.is_file():
        dest_cap = preproc / "mid_length_captions_73K.npy"
        if not dest_cap.exists():
            shutil.copy2(cap_src, dest_cap)
            report.exports.append(str(dest_cap))
    else:
        report.errors.append(f"missing captions: {cap_src}")

    stimuli_dir = root / "nsddata_stimuli" / "stimuli"
    stimuli_dir.mkdir(parents=True, exist_ok=True)
    if not skip_stimuli:
        _acquire_stimuli_assets(
            stimuli_dir,
            report,
            external_stimuli_root=external_stimuli_root,
            track_paths=paths,
            skip_hf_download=skip_hf_stimuli_download,
        )
        pkl3_path = stimuli_dir / "nsdimagery_stimuli.pkl3"
        if not pkl3_path.is_file():
            try:
                manifest = NsdImageryTestManifest.model_validate_json(
                    (manifests_dir() / "nsd_imagery_test_manifest_v1.json").read_text()
                )
                trials = load_reference_trials_subject1(manifest)
                write_nsdimagery_stimuli_pkl3(pkl3_path, trials, manifest)
                report.stimuli_acquired["nsdimagery_stimuli.pkl3"] = "built_from_official_nsd_imagery_trials"
            except OSError as exc:
                report.errors.append(f"cannot build pkl3: {exc}")

        if not (stimuli_dir / "imagery_stimuli_18.pt").is_file():
            report.errors.append(
                "imagery_stimuli_18.pt missing — HF acquire from reesekneeland/umn-imagery failed "
                "or was skipped; use --external-stimuli-root, run acquire-stimuli, or sync "
                "nsddata_stimuli to scratch; do not fabricate tensors"
            )

    for subj in gate_subjects:
        h5_name = f"betas_all_subj{subj:02d}_fp32_renorm.hdf5"
        _export_perception_betas(subj, root / h5_name, report)
        preproc_subj = preproc / f"subject{subj}"
        preproc_subj.mkdir(parents=True, exist_ok=True)
        _export_imagery_pt(subj, preproc_subj / "nsd_imagery.pt", report)

    cache_dir = paths.scratch_root / "cache" / "track_a"
    cache_dir.mkdir(parents=True, exist_ok=True)
    hf_weights = frozen_weights_dir() / "mirage_hf"
    for name in TRACK_A_CACHE_WEIGHT_FILES:
        _symlink_or_copy(hf_weights / name, cache_dir / name, report)

    return report


def write_materialise_report(report: MaterialiseReport, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "mirage_dataset_root": str(report.mirage_root),
        "subjects": report.subjects,
        "symlinks": report.symlinks,
        "exports": report.exports,
        "stimuli_acquired": report.stimuli_acquired,
        "errors": report.errors,
        "status": "pass" if report.ok else "fail",
        "finished_at": datetime.now(timezone.utc).isoformat(),
    }
    path = out_dir / "materialise_report.json"
    path.write_text(json.dumps(payload, indent=2) + "\n")
    return path