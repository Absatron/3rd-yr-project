"""HC-04 leakage perturbation tests (T-022)."""

from __future__ import annotations

from pathlib import Path

import h5py
import numpy as np
import pandas as pd
import pytest

from mirage_ablation.ingest.preprocess import (
    fit_perception_norm,
    mean_imagery_reps,
    select_norm_fit_rows,
    zscore_imagery_by_run,
)


def _perception_trials(n_rows: int = 6) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "subject_id": np.int8(1),
            "shared1000": [False, False, True, False, False, True][:n_rows],
            "coco_image_id": [101, 102, 103, 104, 105, 106][:n_rows],
            "global_trial_index": np.arange(n_rows),
        }
    )


def _write_perception_h5(path: Path, data: np.ndarray) -> None:
    with h5py.File(path, "w") as f:
        ds = f.create_dataset("betas", data=data.astype(np.float32))
        ds.attrs["beta_version"] = "betas_fithrf_GLMdenoise_RR"
        ds.attrs["n_sessions"] = 1


def test_imagery_scale_does_not_change_perception_norm_stats(tmp_path):
    perception = np.linspace(0, 1, 24, dtype=np.float32).reshape(6, 4)
    imagery = perception.copy()
    h5_path = tmp_path / "perception.h5"
    _write_perception_h5(h5_path, perception)
    trials = _perception_trials()
    fit_rows = select_norm_fit_rows(trials, "A")
    base = fit_perception_norm(h5_path, fit_rows)
    imagery *= 1000.0
    again = fit_perception_norm(h5_path, fit_rows)
    assert base.mean.tobytes() == again.mean.tobytes()
    assert base.std.tobytes() == again.std.tobytes()


def test_setting_a_norm_ignores_shared1000_but_not_training(tmp_path):
    perception = np.arange(24, dtype=np.float32).reshape(6, 4)
    h5_path = tmp_path / "perception.h5"
    _write_perception_h5(h5_path, perception)
    trials = _perception_trials()
    fit_rows = select_norm_fit_rows(trials, "A")
    base = fit_perception_norm(h5_path, fit_rows)
    perturbed = perception.copy()
    perturbed[2] += 500.0  # shared1000 row
    _write_perception_h5(h5_path, perturbed)
    shared_only = fit_perception_norm(h5_path, fit_rows)
    assert base.mean.tobytes() == shared_only.mean.tobytes()
    perturbed[0] += 900.0  # training row
    _write_perception_h5(h5_path, perturbed)
    changed = fit_perception_norm(h5_path, fit_rows)
    assert changed.mean.tobytes() != base.mean.tobytes()


def test_imagery_zscore_perturbation_localized_to_run_block():
    trials = pd.DataFrame(
        {
            "run_label": ["imgA_1"] * 3 + ["imgB_1"] * 3,
            "run_type": ["imagery"] * 6,
            "beta_index": np.arange(6),
            "stimulus_id": [None] * 6,
        }
    )
    betas = np.stack(
        [
            np.linspace(0, 1, 3),
            np.linspace(2, 3, 3),
            np.linspace(4, 5, 3),
            np.linspace(0, 1, 3),
            np.linspace(2, 3, 3),
            np.linspace(4, 5, 3),
        ],
        axis=0,
    ).astype(np.float32)
    base = zscore_imagery_by_run(betas, trials)
    perturbed = betas.copy()
    perturbed[0] += 50.0
    changed = zscore_imagery_by_run(perturbed, trials)
    assert np.array_equal(base[3:6], changed[3:6])
    assert not np.array_equal(base[0:3], changed[0:3])


def test_fit_perception_norm_rejects_imagery_betas(tmp_path):
    path = tmp_path / "imagery.h5"
    with h5py.File(path, "w") as f:
        f.create_dataset("betas", data=np.zeros((720, 2), dtype=np.float32))
    with pytest.raises(ValueError):
        fit_perception_norm(path, np.array([0]))


def test_imagery_mean16_invariant_to_vision_and_attention_perturbation():
    n_img = 16
    rows = (
        [{"run_type": "vision", "run_label": "visA", "stimulus_id": None}]
        + [
            {
                "run_type": "imagery",
                "run_label": "imgA_1",
                "stimulus_id": "s1",
            }
        ]
        * n_img
        + [{"run_type": "attention", "run_label": "attA", "stimulus_id": None}]
    )
    trials = pd.DataFrame(rows)
    trials["beta_index"] = np.arange(len(rows), dtype=np.int16)
    rng = np.random.default_rng(2)
    z = rng.normal(size=(len(rows), 5)).astype(np.float32)
    base_mean, _, _ = mean_imagery_reps(z, trials, ["s1"])
    z2 = z.copy()
    z2[0] += 100
    z2[-1] -= 200
    again, _, _ = mean_imagery_reps(z2, trials, ["s1"])
    np.testing.assert_allclose(base_mean, again)


def test_setting_b_norm_ignores_audit_excluded_training_trial(tmp_path):
    trials = pd.DataFrame(
        {
            "subject_id": np.int8(2),
            "shared1000": [False, False, False],
            "coco_image_id": [353830, 200, 201],
            "global_trial_index": np.arange(3),
        }
    )
    data = np.array([[1, 0], [2, 0], [3, 0]], dtype=np.float32)
    h5_path = tmp_path / "perception.h5"
    _write_perception_h5(h5_path, data)
    audit = {
        "clip_audit_status": "complete",
        "per_subject": {
            str(s): {
                "exact_seen": [],
                "semantic_neighbours": [],
                "setting_b_excluded_image_ids": [],
                "conceptual_lemma_caption_matches": [],
            }
            for s in range(1, 9)
        },
    }
    audit["per_subject"]["2"]["exact_seen"] = [{"stimulus_id": "x", "coco_id": 353830}]
    fit_rows = select_norm_fit_rows(trials, "B", audit=audit)
    base = fit_perception_norm(h5_path, fit_rows, setting="B")
    perturbed = data.copy()
    perturbed[0] += 500.0  # excluded coco 353830
    _write_perception_h5(h5_path, perturbed)
    again = fit_perception_norm(h5_path, fit_rows, setting="B")
    assert base.mean.tobytes() == again.mean.tobytes()