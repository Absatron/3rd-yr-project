"""S2 preprocessing: perception z-norm and imagery per-run z-score."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Sequence

import h5py
import numpy as np
import pandas as pd

from mirage_ablation.config.paths import manifests_dir

NormSetting = Literal["A", "B"]
IMAGERY_TRIAL_COUNT = 720
ROW_CHUNK = 64
STD_EPS = 1e-6


class SettingBUnavailable(RuntimeError):
    """Setting B norm/split blocked on incomplete overlap audit (B11)."""


@dataclass(frozen=True)
class NormStats:
    mean: np.ndarray
    std: np.ndarray
    ddof: int
    n_fit_trials: int
    fit_trial_index_sha256: str
    setting: NormSetting
    beta_version: str
    zero_std_voxel_count: int


def load_overlap_audit() -> dict:
    path = manifests_dir() / "stimulus_overlap_audit.json"
    return json.loads(path.read_text())


def _audit_subject_keys(audit: dict) -> set[str]:
    per = audit.get("per_subject")
    if not isinstance(per, dict):
        return set()
    return {str(k) for k in per.keys()}


def _setting_b_excluded_coco_ids(audit: dict, subject_id: int) -> set[int]:
    subj = audit.get("per_subject", {}).get(str(subject_id))
    if not subj:
        return set()
    cocos: set[int] = set()
    for entry in subj.get("exact_seen", []) or []:
        if "coco_id" in entry and entry["coco_id"] is not None:
            cocos.add(int(entry["coco_id"]))
    for entry in subj.get("semantic_neighbours", []) or []:
        if "coco_id" in entry and entry["coco_id"] is not None:
            cocos.add(int(entry["coco_id"]))
    for entry in subj.get("conceptual_lemma_caption_matches", []) or []:
        if isinstance(entry, dict) and "coco_id" in entry and entry["coco_id"] is not None:
            cocos.add(int(entry["coco_id"]))
    for cid in subj.get("setting_b_excluded_image_ids", []) or []:
        cocos.add(int(cid))
    return cocos


def select_norm_fit_rows(
    perception_trials: pd.DataFrame,
    setting: NormSetting,
    *,
    audit: dict | None = None,
) -> np.ndarray:
    """Row indices into perception.h5 for norm fitting (train-only, setting-specific)."""
    if "shared1000" not in perception_trials.columns:
        raise ValueError("perception_trials missing shared1000 column")
    n_rows = len(perception_trials)
    indices = np.flatnonzero(~perception_trials["shared1000"].to_numpy(dtype=bool))
    if setting == "A":
        return indices.astype(np.int64, copy=False)

    audit = audit if audit is not None else load_overlap_audit()
    if audit.get("clip_audit_status") != "complete":
        raise SettingBUnavailable(
            f"clip_audit_status={audit.get('clip_audit_status')!r}; "
            "Setting B requires complete CLIP overlap audit (B11)"
        )
    subjects_required = {str(s) for s in range(1, 9)}
    if _audit_subject_keys(audit) != subjects_required:
        missing = sorted(subjects_required - _audit_subject_keys(audit))
        raise SettingBUnavailable(
            f"audit per_subject missing subjects {missing}; D8 requires all 8"
        )

    subject_id = int(perception_trials["subject_id"].iloc[0])
    excluded = _setting_b_excluded_coco_ids(audit, subject_id)
    if not excluded:
        return indices.astype(np.int64, copy=False)

    coco = perception_trials["coco_image_id"].to_numpy(dtype=np.int64)
    mask = ~perception_trials["shared1000"].to_numpy(dtype=bool)
    if excluded:
        mask &= ~np.isin(coco, list(excluded))
    return np.flatnonzero(mask).astype(np.int64)


def _fit_rows_sha256(fit_rows: np.ndarray) -> str:
    ordered = np.sort(fit_rows.astype(np.int64, copy=False))
    payload = ordered.tobytes()
    return hashlib.sha256(payload).hexdigest()


def fit_perception_norm(
    perception_h5: Path | h5py.File,
    fit_rows: Sequence[int] | np.ndarray,
    *,
    setting: NormSetting = "A",
) -> NormStats:
    """Chunked two-pass mean/std (ddof=1) on fit_rows only."""
    fit_rows = np.asarray(fit_rows, dtype=np.int64)
    if fit_rows.ndim != 1:
        raise TypeError("fit_rows must be a 1-D index array")
    if fit_rows.size == 0:
        raise ValueError("fit_rows is empty")

    close_file = False
    if isinstance(perception_h5, Path):
        h5f = h5py.File(perception_h5, "r")
        close_file = True
    else:
        h5f = perception_h5

    try:
        if "betas" not in h5f:
            raise ValueError("missing dataset betas")
        ds = h5f["betas"]
        attrs = dict(ds.attrs)
        if attrs.get("n_sessions") is None:
            raise ValueError("refusing non-perception betas: missing n_sessions attr")
        n_rows, n_vox = int(ds.shape[0]), int(ds.shape[1])
        if n_rows == IMAGERY_TRIAL_COUNT:
            raise ValueError("refusing imagery betas for perception normalisation")
        if fit_rows.min() < 0 or fit_rows.max() >= n_rows:
            raise ValueError("fit_rows contain indices outside perception table")

        beta_version = str(attrs.get("beta_version", ""))
        n_fit = int(fit_rows.size)
        mean = np.zeros(n_vox, dtype=np.float64)
        for start in range(0, n_fit, ROW_CHUNK):
            chunk_idx = fit_rows[start : start + ROW_CHUNK]
            block = ds[chunk_idx].astype(np.float64, copy=False)
            mean += block.sum(axis=0)
        mean /= n_fit

        m2 = np.zeros(n_vox, dtype=np.float64)
        for start in range(0, n_fit, ROW_CHUNK):
            chunk_idx = fit_rows[start : start + ROW_CHUNK]
            block = ds[chunk_idx].astype(np.float64, copy=False)
            diff = block - mean
            m2 += (diff * diff).sum(axis=0)
        if n_fit < 2:
            std = np.zeros(n_vox, dtype=np.float64)
        else:
            std = np.sqrt(m2 / (n_fit - 1))

        zero_std = int(np.sum(std == 0))
        sha = _fit_rows_sha256(fit_rows)
        return NormStats(
            mean=mean,
            std=std,
            ddof=1,
            n_fit_trials=n_fit,
            fit_trial_index_sha256=sha,
            setting=setting,
            beta_version=beta_version,
            zero_std_voxel_count=zero_std,
        )
    finally:
        if close_file:
            h5f.close()


def apply_norm(
    perception_h5: Path | h5py.File,
    stats: NormStats,
    out_path: Path,
    *,
    run_id: str,
    git_commit: str,
) -> int:
    """Write z-scored perception betas for all trials; return zero-std voxel count applied."""
    close_in = isinstance(perception_h5, Path)
    if close_in:
        h5_in = h5py.File(perception_h5, "r")
    else:
        h5_in = perception_h5
    ds_in = h5_in["betas"]
    n_rows, n_vox = int(ds_in.shape[0]), int(ds_in.shape[1])
    in_attrs = dict(ds_in.attrs)

    tmp = out_path.with_suffix(out_path.suffix + ".tmp")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    safe_std = stats.std.copy()
    zero_mask = safe_std == 0
    safe_std[zero_mask] = 1.0
    applied_zero = int(zero_mask.sum())

    with h5py.File(tmp, "w") as h5_out:
        ds_out = h5_out.create_dataset(
            "betas",
            shape=(n_rows, n_vox),
            dtype=np.float32,
            chunks=(min(ROW_CHUNK, max(1, n_rows)), n_vox),
        )
        for start in range(0, n_rows, ROW_CHUNK):
            end = min(start + ROW_CHUNK, n_rows)
            block = ds_in[start:end].astype(np.float64, copy=False)
            z = (block - stats.mean) / safe_std
            z[:, zero_mask] = 0.0
            ds_out[start:end] = z.astype(np.float32, copy=False)
        for key, val in in_attrs.items():
            ds_out.attrs[key] = val
        ds_out.attrs["norm_setting"] = stats.setting
        ds_out.attrs["norm_fit_trials"] = stats.n_fit_trials
        ds_out.attrs["norm_fit_trial_index_sha256"] = stats.fit_trial_index_sha256
        ds_out.attrs["git_commit"] = git_commit
        ds_out.attrs["run_id"] = run_id

    import os

    os.replace(tmp, out_path)
    if close_in:
        h5_in.close()
    return applied_zero


def save_norm_stats(path: Path, stats: NormStats) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.stem}.tmp{path.suffix}")
    np.savez_compressed(
        tmp,
        mean=stats.mean.astype(np.float64),
        std=stats.std.astype(np.float64),
        ddof=np.int32(stats.ddof),
        n_fit_trials=np.int32(stats.n_fit_trials),
        fit_trial_index_sha256=stats.fit_trial_index_sha256,
        setting=stats.setting,
        beta_version=stats.beta_version,
        zero_std_voxel_count=np.int32(stats.zero_std_voxel_count),
    )
    import os

    os.replace(tmp, path)


def zscore_imagery_by_run(
    imagery_betas: np.ndarray,
    imagery_trials: pd.DataFrame,
) -> np.ndarray:
    if imagery_betas.shape[0] != len(imagery_trials):
        raise ValueError("imagery_betas rows must match imagery_trials")
    out = np.empty_like(imagery_betas, dtype=np.float32)
    labels = imagery_trials["run_label"].to_numpy()
    unique_labels = imagery_trials["run_label"].drop_duplicates().tolist()
    for run_label in unique_labels:
        rows = np.flatnonzero(labels == run_label)
        block = imagery_betas[rows].astype(np.float64, copy=False)
        mu = block.mean(axis=0)
        if block.shape[0] < 2:
            std = np.zeros(block.shape[1], dtype=np.float64)
        else:
            std = block.std(axis=0, ddof=1)
        denom = std + STD_EPS
        z = (block - mu) / denom
        out[rows] = z.astype(np.float32, copy=False)
    return out


class ImageryRepCountError(ValueError):
    """Imagery stimulus does not have exactly 16 repetition trials."""


def mean_imagery_reps(
    imagery_z: np.ndarray,
    imagery_trials: pd.DataFrame,
    manifest_stimulus_ids: Sequence[str],
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    imagery_only = imagery_trials[imagery_trials["run_type"] == "imagery"]
    betas_rows: list[np.ndarray] = []
    n_reps: list[int] = []
    for sid in manifest_stimulus_ids:
        sub = imagery_only[imagery_only["stimulus_id"] == sid]
        if sub.empty:
            raise ImageryRepCountError(f"stimulus_id {sid!r} has no imagery trials")
        if len(sub) != 16:
            raise ImageryRepCountError(
                f"stimulus_id {sid!r} expected 16 reps, got {len(sub)}"
            )
        beta_idx = sub["beta_index"].to_numpy(dtype=np.int64)
        block = imagery_z[beta_idx]
        betas_rows.append(block.mean(axis=0))
        n_reps.append(16)
    betas = np.stack(betas_rows, axis=0).astype(np.float32, copy=False)
    return (
        betas,
        np.array(manifest_stimulus_ids, dtype=object),
        np.array(n_reps, dtype=np.int16),
    )


def write_imagery_z_h5(
    imagery_z: np.ndarray,
    template_attrs: dict,
    out_path: Path,
    *,
    run_id: str,
    git_commit: str,
) -> None:
    tmp = out_path.with_suffix(out_path.suffix + ".tmp")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with h5py.File(tmp, "w") as f:
        ds = f.create_dataset(
            "betas",
            data=imagery_z,
            dtype=np.float32,
            chunks=(min(ROW_CHUNK, imagery_z.shape[0]), imagery_z.shape[1]),
        )
        for key, val in template_attrs.items():
            if key != "n_sessions":
                ds.attrs[key] = val
        ds.attrs["git_commit"] = git_commit
        ds.attrs["run_id"] = run_id
    import os

    os.replace(tmp, out_path)


def write_imagery_mean16_npz(
    path: Path,
    betas: np.ndarray,
    stimulus_ids: np.ndarray,
    n_reps: np.ndarray,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.stem}.tmp{path.suffix}")
    np.savez_compressed(
        tmp,
        betas=betas,
        stimulus_ids=stimulus_ids,
        n_reps=n_reps,
    )
    import os

    os.replace(tmp, path)