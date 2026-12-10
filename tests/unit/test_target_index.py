"""T-033 target index unit tests."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from mirage_ablation.config.paths import manifests_dir
from mirage_ablation.config.schema import NsdImageryTestManifest
from mirage_ablation.targets.index import (
    ImageryLeakError,
    build_target_index,
    check_no_imagery_leak,
)


def _manifest() -> NsdImageryTestManifest:
    path = manifests_dir() / "nsd_imagery_test_manifest_v1.json"
    if not path.is_file():
        pytest.skip("manifest missing")
    return NsdImageryTestManifest.model_validate_json(path.read_text())


def _trial_row(nsd_id: int, coco: int, subj: int, shared: bool) -> dict:
    return {
        "subject_id": np.int8(subj),
        "session_id": np.int16(1),
        "run_id": np.int8(1),
        "trial_in_session": np.int16(1),
        "global_trial_index": np.int32(0),
        "nsd_id": np.int32(nsd_id),
        "coco_image_id": np.int64(coco),
        "shared1000": shared,
        "rep_index": np.int8(0),
    }


def test_shared1000_never_in_index():
    tables = {
        1: pd.DataFrame(
            [
                _trial_row(1, 100, 1, False),
                _trial_row(2, 200, 1, True),
            ]
        )
    }
    index = build_target_index(tables, _manifest(), {"per_subject": {}})
    assert set(index["nsd_id"].astype(int)) == {1}


def test_unaudited_overlap_raises():
    tables = {2: pd.DataFrame([_trial_row(30857, 353830, 2, False)])}
    audit = {"per_subject": {"2": {"exact_seen": []}}}
    with pytest.raises(ImageryLeakError):
        build_target_index(tables, _manifest(), audit)


def test_audited_overlap_passes():
    tables = {2: pd.DataFrame([_trial_row(30857, 353830, 2, False)])}
    audit = {
        "per_subject": {
            "2": {
                "exact_seen": [
                    {"stimulus_id": "complex_nsd30857", "coco_id": 353830}
                ]
            }
        }
    }
    index = build_target_index(tables, _manifest(), audit)
    assert bool(index.iloc[0]["imagery_overlap"])
    exc = check_no_imagery_leak(index, audit)
    assert len(exc) == 1
    assert exc[0]["subject_id"] == 2