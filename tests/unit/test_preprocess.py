"""Unit tests for S2 preprocess helpers (T-020, T-021)."""

from __future__ import annotations

from pathlib import Path

import h5py
import numpy as np
import pandas as pd
import pytest

from mirage_ablation.ingest.preprocess import (
    ImageryRepCountError,
    SettingBUnavailable,
    apply_norm,
    fit_perception_norm,
    load_overlap_audit,
    mean_imagery_reps,
    select_norm_fit_rows,
    zscore_imagery_by_run,
)


def _write_perception_h5(path: Path, data: np.ndarray) -> None:
    with h5py.File(path, "w") as f:
        ds = f.create_dataset("betas", data=data.astype(np.float32))
        ds.attrs["beta_version"] = "betas_fithrf_GLMdenoise_RR"
        ds.attrs["n_sessions"] = 2


def _write_imagery_h5(path: Path, data: np.ndarray) -> None:
    with h5py.File(path, "w") as f:
        ds = f.create_dataset("betas", data=data.astype(np.float32))
        ds.attrs["beta_version"] = "betas_fithrf_GLMdenoise_RR"


def test_fit_perception_norm_matches_numpy_reference(tmp_path):
    rng = np.random.default_rng(0)
    data = rng.normal(size=(40, 8)).astype(np.float32)
    h5_path = tmp_path / "perception.h5"
    _write_perception_h5(h5_path, data)
    fit_rows = np.arange(10, 30)
    stats = fit_perception_norm(h5_path, fit_rows)
    ref = data[fit_rows].astype(np.float64)
    np.testing.assert_allclose(stats.mean, ref.mean(axis=0), atol=1e-6)
    np.testing.assert_allclose(stats.std, ref.std(axis=0, ddof=1), atol=1e-6)


def test_apply_norm_betas_dataset_contract(tmp_path):
    data = np.arange(20, dtype=np.float32).reshape(5, 4)
    h5_path = tmp_path / "perception.h5"
    _write_perception_h5(h5_path, data)
    fit_rows = np.array([1, 2, 3])
    stats = fit_perception_norm(h5_path, fit_rows, setting="A")
    out = tmp_path / "perception_z_setting_a.h5"
    apply_norm(h5_path, stats, out, run_id="t", git_commit="abc")
    with h5py.File(out, "r") as f:
        assert "betas" in f
        assert f["betas"].dtype == np.float32
        assert f["betas"].shape == data.shape
        safe_std = stats.std.copy()
        safe_std[safe_std == 0] = 1.0
        ref = (data[2].astype(np.float64) - stats.mean) / safe_std
        ref[stats.std == 0] = 0.0
        np.testing.assert_allclose(f["betas"][2], ref, atol=1e-5)


def test_select_norm_setting_b_raises_on_pending_audit():
    trials = pd.DataFrame(
        {
            "subject_id": [1] * 3,
            "shared1000": [False, False, True],
            "coco_image_id": [1, 2, 3],
        }
    )
    audit = load_overlap_audit()
    if audit.get("clip_audit_status") == "complete":
        pytest.skip("audit already complete in repo")
    with pytest.raises(SettingBUnavailable):
        select_norm_fit_rows(trials, "B", audit=audit)


def test_zscore_imagery_blocks_zero_mean_unit_std():
    rng = np.random.default_rng(1)
    imagery = rng.normal(size=(12, 5)).astype(np.float32)
    trials = pd.DataFrame(
        {
            "run_label": ["imgA_1"] * 6 + ["imgB_1"] * 6,
            "run_type": ["imagery"] * 12,
            "beta_index": np.arange(12),
            "stimulus_id": [None] * 12,
        }
    )
    z = zscore_imagery_by_run(imagery, trials)
    for label in ("imgA_1", "imgB_1"):
        rows = trials["run_label"] == label
        block = z[rows.to_numpy()]
        np.testing.assert_allclose(block.mean(axis=0), 0.0, atol=1e-5)
        np.testing.assert_allclose(block.std(axis=0, ddof=1), 1.0, atol=1e-5)


def test_mean_imagery_reps_raises_on_fifteen_reps():
    imagery_z = np.zeros((4, 3), dtype=np.float32)
    trials = pd.DataFrame(
        {
            "run_type": ["imagery"] * 4,
            "stimulus_id": ["s1"] * 4,
            "beta_index": np.arange(4),
            "run_label": ["imgA_1"] * 4,
        }
    )
    with pytest.raises(ImageryRepCountError):
        mean_imagery_reps(imagery_z, trials, ["s1"])


def test_fit_perception_norm_rejects_imagery_h5(tmp_path):
    imagery = np.zeros((720, 4), dtype=np.float32)
    path = tmp_path / "imagery.h5"
    _write_imagery_h5(path, imagery)
    with pytest.raises(ValueError, match="n_sessions"):
        fit_perception_norm(path, np.array([0, 1]))


def test_s2_outputs_exist_requires_full_pass_not_imagery_only(tmp_path):
    from mirage_ablation.ingest.s2_run import resolve_s2_paths, s2_outputs_exist

    paths_b = resolve_s2_paths(1, "B")
    paths_b.out_dir = tmp_path
    paths_b.perception_z = tmp_path / "perception_z_setting_b.h5"
    paths_b.norm_stats = tmp_path / "norm_stats_setting_b.npz"
    paths_b.imagery_z = tmp_path / "imagery_z.h5"
    paths_b.imagery_mean16 = tmp_path / "imagery_mean16.npz"

    paths_b.imagery_z.write_bytes(b"1")
    assert not s2_outputs_exist(paths_b)

    paths_b.perception_z.write_bytes(b"1")
    assert not s2_outputs_exist(paths_b)

    paths_b.norm_stats.write_bytes(b"1")
    assert not s2_outputs_exist(paths_b)

    paths_b.imagery_mean16.write_bytes(b"1")
    assert s2_outputs_exist(paths_b)