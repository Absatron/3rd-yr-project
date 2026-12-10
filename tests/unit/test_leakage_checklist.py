"""Leakage checklist unit tests (T-043)."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from mirage_ablation.splits.leakage import (
    ALLOWED_DEFERRED,
    ChecklistItem,
    checklist_exit_code,
    run_checklist,
)


def test_exit_code_fail_on_any_fail():
    items = [
        ChecklistItem("L1", "a", "PASS", "ok", {}),
        ChecklistItem("L2", "b", "FAIL", "bad", {}),
    ]
    assert checklist_exit_code(items) == 1


def test_exit_code_disallowed_deferred():
    items = [
        ChecklistItem("L4", "x", "DEFERRED", "nope", {}),
    ]
    assert checklist_exit_code(items) == 1


def test_exit_code_allowed_deferred_l3_l7():
    items = [
        ChecklistItem("L3", "x", "DEFERRED", "setting_b_unavailable:B11", {}),
        ChecklistItem("L7", "y", "DEFERRED", "s0_3_pending", {}),
    ]
    assert checklist_exit_code(items) == 0
    assert ALLOWED_DEFERRED == frozenset({"L3", "L7"})


def _minimal_splits_layout(data_root: Path, manifest_sha: str) -> None:
    sha_short = manifest_sha[:12]
    split_dir = data_root / "processed" / "splits" / sha_short / "setting_a"
    split_dir.mkdir(parents=True)
    train = pd.DataFrame(
        {
            "subject_id": [np.int8(1)],
            "role": ["train"],
            "global_trial_index": [np.int32(0)],
            "session_id": [np.int16(1)],
            "run_id": [np.int8(1)],
            "trial_in_session": [np.int16(1)],
            "nsd_id": [np.int32(5)],
            "coco_image_id": [np.int64(50)],
            "rep_index": [np.int8(0)],
            "target_row": [np.int32(0)],
        }
    )
    train.to_parquet(split_dir / "train_indices.parquet", index=False)
    eval_df = pd.DataFrame(
        {
            "subject_id": [np.int8(1)],
            "stimulus_id": ["simple_a"],
            "type": ["simple"],
            "imagery_mean_row": [np.int16(0)],
        }
    )
    eval_df.to_parquet(split_dir / "test_index.parquet", index=False)
    eval_df.assign(subject_id=np.int8(3)).to_parquet(
        split_dir / "tune_imagery_index.parquet", index=False
    )
    meta = {
        "manifest_sha256": manifest_sha,
        "audit_sha256": "b" * 64,
        "setting": "A",
    }
    (split_dir / "split_meta.json").write_text(json.dumps(meta))


@pytest.mark.parametrize(
    "l3_status,l7_status,expect",
    [
        ("DEFERRED", "DEFERRED", 0),
        ("FAIL", "PASS", 1),
    ],
)
def test_checklist_exit_with_overrides(monkeypatch, tmp_path, l3_status, l7_status, expect):
    monkeypatch.chdir(tmp_path)

    def fake_run(_setting: str = "A"):
        return [
            ChecklistItem("L3", "d", l3_status, "r", {}),  # type: ignore[arg-type]
            ChecklistItem("L7", "d", l7_status, "r", {}),  # type: ignore[arg-type]
        ]

    monkeypatch.setattr("mirage_ablation.splits.leakage.run_checklist", fake_run)
    items = fake_run()
    assert checklist_exit_code(items) == expect