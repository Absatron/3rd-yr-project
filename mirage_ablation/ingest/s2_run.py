"""S2 stage writer (normalisation + imagery z-score / mean16)."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import h5py
import numpy as np
import pandas as pd

from mirage_ablation.config.paths import betas_dir, betas_masked_dir
from mirage_ablation.config.schema import NsdImageryTestManifest
from mirage_ablation.ingest.preprocess import (
    NormSetting,
    SettingBUnavailable,
    apply_norm,
    fit_perception_norm,
    load_overlap_audit,
    mean_imagery_reps,
    save_norm_stats,
    select_norm_fit_rows,
    write_imagery_mean16_npz,
    write_imagery_z_h5,
    zscore_imagery_by_run,
)
from mirage_ablation.provenance import git_commit_short


@dataclass
class S2Paths:
    out_dir: Path
    perception_z: Path
    norm_stats: Path
    imagery_z: Path
    imagery_mean16: Path


def resolve_s2_paths(subject: int, norm_setting: NormSetting) -> S2Paths:
    out = betas_masked_dir(subject)
    key = norm_setting.lower()
    return S2Paths(
        out_dir=out,
        perception_z=out / f"perception_z_setting_{key}.h5",
        norm_stats=out / f"norm_stats_setting_{key}.npz",
        imagery_z=out / "imagery_z.h5",
        imagery_mean16=out / "imagery_mean16.npz",
    )


def s2_outputs_exist(paths: S2Paths) -> bool:
    """True only when a full S2 pass for this setting already wrote all four artifacts."""
    norm_done = paths.perception_z.is_file() and paths.norm_stats.is_file()
    imagery_done = paths.imagery_z.is_file() and paths.imagery_mean16.is_file()
    return norm_done and imagery_done


def _read_beta_version(h5_path: Path) -> str:
    with h5py.File(h5_path, "r") as f:
        return str(f["betas"].attrs["beta_version"])


def run_s2_subject(
    *,
    subject: int,
    beta_version: str,
    manifest: NsdImageryTestManifest,
    norm_setting: NormSetting,
    overwrite: bool,
    run_id: str,
    report_path: Path,
) -> dict[str, object]:
    s1_dir = betas_dir(subject)
    perception_h5 = s1_dir / "perception.h5"
    imagery_h5 = s1_dir / "imagery.h5"
    perception_parquet = s1_dir / "perception_trials.parquet"
    imagery_parquet = s1_dir / "imagery_trials.parquet"

    for path in (perception_h5, imagery_h5, perception_parquet, imagery_parquet):
        if not path.is_file():
            raise FileNotFoundError(f"missing S1 output: {path}")

    paths = resolve_s2_paths(subject, norm_setting)
    if s2_outputs_exist(paths) and not overwrite:
        raise FileExistsError(f"S2 outputs exist under {paths.out_dir} (use --overwrite)")

    p_ver = _read_beta_version(perception_h5)
    i_ver = _read_beta_version(imagery_h5)
    if p_ver != i_ver or p_ver != beta_version:
        raise ValueError(
            f"beta_version mismatch: cli={beta_version} perception={p_ver} imagery={i_ver}"
        )

    perception_trials = pd.read_parquet(perception_parquet)
    imagery_trials = pd.read_parquet(imagery_parquet)
    with h5py.File(perception_h5, "r") as f:
        n_perception_h5 = int(f["betas"].shape[0])
    if len(perception_trials) != n_perception_h5:
        raise ValueError(
            f"perception trial rows ({len(perception_trials)}) != "
            f"perception.h5 rows ({n_perception_h5})"
        )
    with h5py.File(imagery_h5, "r") as f:
        n_imagery_h5 = int(f["betas"].shape[0])
    if len(imagery_trials) != n_imagery_h5:
        raise ValueError(
            f"imagery trial rows ({len(imagery_trials)}) != "
            f"imagery.h5 rows ({n_imagery_h5})"
        )
    audit = load_overlap_audit()
    fit_rows = select_norm_fit_rows(perception_trials, norm_setting, audit=audit)
    stats = fit_perception_norm(
        perception_h5, fit_rows, setting=norm_setting
    )

    git_commit = git_commit_short() or ""
    paths.out_dir.mkdir(parents=True, exist_ok=True)

    zero_applied = apply_norm(
        perception_h5,
        stats,
        paths.perception_z,
        run_id=run_id,
        git_commit=git_commit,
    )
    save_norm_stats(paths.norm_stats, stats)

    with h5py.File(imagery_h5, "r") as f:
        imagery_betas = f["betas"][...]
        imagery_attrs = dict(f["betas"].attrs)

    imagery_z = zscore_imagery_by_run(imagery_betas, imagery_trials)
    stimulus_ids = [s.stimulus_id for s in manifest.imagery_stimuli]
    mean_betas, mean_sids, n_reps = mean_imagery_reps(
        imagery_z, imagery_trials, stimulus_ids
    )
    write_imagery_z_h5(
        imagery_z,
        imagery_attrs,
        paths.imagery_z,
        run_id=run_id,
        git_commit=git_commit,
    )
    write_imagery_mean16_npz(paths.imagery_mean16, mean_betas, mean_sids, n_reps)

    report: dict[str, object] = {
        "subject": subject,
        "beta_version": beta_version,
        "norm_setting": norm_setting,
        "n_fit_trials": int(stats.n_fit_trials),
        "fit_trial_index_sha256": stats.fit_trial_index_sha256,
        "zero_std_voxels_fit": stats.zero_std_voxel_count,
        "zero_std_voxels_applied": zero_applied,
        "imagery_rows": int(len(imagery_trials)),
        "imagery_mean_rows": int(mean_betas.shape[0]),
        "imagery_mean_n_reps_min": int(n_reps.min()),
        "imagery_mean_n_reps_max": int(n_reps.max()),
        "voxel_count": int(mean_betas.shape[1]),
        "pass": bool(np.all(n_reps == 16) and stats.n_fit_trials > 0),
        "finished_at": datetime.now(timezone.utc).isoformat(),
    }
    report_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_report = report_path.with_suffix(".json.tmp")
    tmp_report.write_text(json.dumps(report, indent=2))
    os.replace(tmp_report, report_path)
    return report