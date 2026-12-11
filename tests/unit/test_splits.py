"""S4 split builder tests (T-042)."""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from mirage_ablation.config.schema import NsdImageryTestManifest
from mirage_ablation.config.subjects import TEST_SUBJECTS, TRIALS_PER_SESSION, TUNE_SUBJECTS
from mirage_ablation.ingest.preprocess import SettingBUnavailable
from mirage_ablation.splits.build_indices import (
    build_setting_a,
    build_setting_b,
    build_test_index,
    build_tune_imagery_index,
    mirage_train_trial_count,
    verify_mirage_train_parity,
)
from mirage_ablation.targets.index import build_target_index


def _write_stim_csv(path: Path) -> None:
    """Minimal stim table for subjects 1 and 3 with MIRAGE-style rep columns."""
    rows = [
        {
            "cocoId": 50,
            "nsdId": 5,
            "shared1000": False,
            "subject1": 1,
            "subject1_rep0": 1,
            "subject1_rep1": 0,
            "subject1_rep2": 0,
            "subject3": 1,
            "subject3_rep0": 1,
            "subject3_rep1": 0,
            "subject3_rep2": 0,
        },
        {
            "cocoId": 60,
            "nsdId": 6,
            "shared1000": False,
            "subject1": 1,
            "subject1_rep0": 0,
            "subject1_rep1": 2,
            "subject1_rep2": 0,
            "subject3": 1,
            "subject3_rep0": 0,
            "subject3_rep1": 2,
            "subject3_rep2": 0,
        },
        {
            "cocoId": 99,
            "nsdId": 9,
            "shared1000": True,
            "subject1": 1,
            "subject1_rep0": 3,
            "subject1_rep1": 0,
            "subject1_rep2": 0,
            "subject3": 0,
            "subject3_rep0": 0,
            "subject3_rep1": 0,
            "subject3_rep2": 0,
        },
        {
            "cocoId": 353830,
            "nsdId": 30857,
            "shared1000": False,
            "subject1": 0,
            "subject1_rep0": 0,
            "subject1_rep1": 0,
            "subject1_rep2": 0,
            "subject3": 1,
            "subject3_rep0": 3,
            "subject3_rep1": 0,
            "subject3_rep2": 0,
        },
    ]
    pd.DataFrame(rows).to_csv(path, index=False)


def _trial_table(subject: int) -> pd.DataFrame:
    if subject == 1:
        return pd.DataFrame(
            [
                {
                    "subject_id": np.int8(1),
                    "session_id": np.int16(1),
                    "run_id": np.int8(1),
                    "trial_in_session": np.int16(1),
                    "global_trial_index": np.int32(0),
                    "nsd_id": np.int32(5),
                    "coco_image_id": np.int64(50),
                    "shared1000": False,
                    "rep_index": np.int8(0),
                },
                {
                    "subject_id": np.int8(1),
                    "session_id": np.int16(1),
                    "run_id": np.int8(1),
                    "trial_in_session": np.int16(2),
                    "global_trial_index": np.int32(1),
                    "nsd_id": np.int32(6),
                    "coco_image_id": np.int64(60),
                    "shared1000": False,
                    "rep_index": np.int8(1),
                },
                {
                    "subject_id": np.int8(1),
                    "session_id": np.int16(1),
                    "run_id": np.int8(1),
                    "trial_in_session": np.int16(3),
                    "global_trial_index": np.int32(2),
                    "nsd_id": np.int32(9),
                    "coco_image_id": np.int64(99),
                    "shared1000": True,
                    "rep_index": np.int8(0),
                },
            ]
        )
    if subject == 3:
        return pd.DataFrame(
            [
                {
                    "subject_id": np.int8(3),
                    "session_id": np.int16(1),
                    "run_id": np.int8(1),
                    "trial_in_session": np.int16(1),
                    "global_trial_index": np.int32(0),
                    "nsd_id": np.int32(5),
                    "coco_image_id": np.int64(50),
                    "shared1000": False,
                    "rep_index": np.int8(0),
                },
                {
                    "subject_id": np.int8(3),
                    "session_id": np.int16(1),
                    "run_id": np.int8(1),
                    "trial_in_session": np.int16(2),
                    "global_trial_index": np.int32(1),
                    "nsd_id": np.int32(6),
                    "coco_image_id": np.int64(60),
                    "shared1000": False,
                    "rep_index": np.int8(1),
                },
                {
                    "subject_id": np.int8(3),
                    "session_id": np.int16(1),
                    "run_id": np.int8(1),
                    "trial_in_session": np.int16(3),
                    "global_trial_index": np.int32(2),
                    "nsd_id": np.int32(30857),
                    "coco_image_id": np.int64(353830),
                    "shared1000": False,
                    "rep_index": np.int8(0),
                },
            ]
        )
    raise ValueError(subject)


@pytest.fixture
def splits_fixture(repo_layout, monkeypatch, tmp_path):
    root = repo_layout
    data = root / "data"
    manifest_src = Path(__file__).resolve().parents[2] / "manifests"
    for name in ("nsd_imagery_test_manifest_v1.json", "stimulus_overlap_audit.json"):
        shutil.copy(manifest_src / name, root / "manifests" / name)
        digest = hashlib.sha256((root / "manifests" / name).read_bytes()).hexdigest()
        (root / "manifests" / f"{name}.sha256").write_text(f"{digest}  {name}\n")

    stim = data / "raw" / "nsd" / "experiments" / "nsd"
    stim.mkdir(parents=True)
    stim_csv = stim / "nsd_stim_info_merged.csv"
    _write_stim_csv(stim_csv)

    manifest = NsdImageryTestManifest.model_validate_json(
        (root / "manifests" / "nsd_imagery_test_manifest_v1.json").read_text()
    )
    audit_src = root / "manifests" / "stimulus_overlap_audit.json"
    audit = json.loads(audit_src.read_text())
    audit["clip_audit_status"] = "complete"
    for subj in range(1, 9):
        audit["per_subject"].setdefault(
            str(subj),
            {
                "exact_seen": [],
                "semantic_neighbours": [],
                "setting_b_excluded_image_ids": [],
                "conceptual_lemma_caption_matches": [],
            },
        )
    audit["per_subject"]["3"]["exact_seen"] = [
        {"stimulus_id": "complex_nsd30857", "coco_id": 353830}
    ]
    audit_path = root / "manifests" / "stimulus_overlap_audit.json"
    audit_path.write_text(json.dumps(audit, indent=2) + "\n")
    digest = hashlib.sha256(audit_path.read_bytes()).hexdigest()
    (root / "manifests" / "stimulus_overlap_audit.json.sha256").write_text(
        f"{digest}  stimulus_overlap_audit.json\n"
    )

    reg_path = Path(__file__).resolve().parents[2] / "runs" / "registry.yaml"
    reg = yaml.safe_load(reg_path.read_text())
    reg["provenance"]["manifest_sha256"] = hashlib.sha256(
        (root / "manifests" / "nsd_imagery_test_manifest_v1.json").read_bytes()
    ).hexdigest()
    reg["provenance"]["audit_sha256"] = digest
    (root / "runs" / "registry.yaml").write_text(yaml.safe_dump(reg, sort_keys=False))

    trial_tables = {1: _trial_table(1), 3: _trial_table(3)}
    target_index = build_target_index(trial_tables, manifest, audit)

    stimulus_order = [s.stimulus_id for s in manifest.imagery_stimuli]
    for subject in (1, 3):
        masked = data / "processed" / "betas_masked" / f"subj{subject:02d}"
        masked.mkdir(parents=True)
        np.savez_compressed(
            masked / "imagery_mean16.npz",
            betas=np.zeros((18, 4), dtype=np.float32),
            stimulus_ids=np.array(stimulus_order, dtype=object),
            n_reps=np.full(18, 16, dtype=np.int16),
        )

    return {
        "stim_csv": stim_csv,
        "trial_tables": trial_tables,
        "target_index": target_index,
        "manifest": manifest,
        "audit": audit,
        "data": data,
        "root": root,
    }


def test_roles_disjoint(splits_fixture):
    train_a = build_setting_a(splits_fixture["trial_tables"], splits_fixture["target_index"])
    tune_rows = train_a[train_a["role"] == "tune"]
    train_rows = train_a[train_a["role"] == "train"]
    assert set(tune_rows["subject_id"].astype(int)) <= set(TUNE_SUBJECTS)
    assert set(train_rows["subject_id"].astype(int)) <= set(TEST_SUBJECTS)
    assert not (set(tune_rows["subject_id"]) & set(train_rows["subject_id"]))


def test_imagery_eval_indices(splits_fixture):
    manifest = splits_fixture["manifest"]
    test_idx = build_test_index(manifest, subjects=(1,))
    tune_idx = build_tune_imagery_index(manifest, subjects=(3,))
    assert len(test_idx) == 18
    assert len(tune_idx) == 18
    assert set(test_idx["subject_id"].astype(int)) <= set(TEST_SUBJECTS)
    assert set(tune_idx["subject_id"].astype(int)) <= set(TUNE_SUBJECTS)


def test_perception_only_global_indices(splits_fixture):
    train_a = build_setting_a(splits_fixture["trial_tables"], splits_fixture["target_index"])
    for _, row in train_a.iterrows():
        subj = int(row["subject_id"])
        assert int(row["global_trial_index"]) < 1 * TRIALS_PER_SESSION


def test_setting_a_no_shared1000(splits_fixture):
    train_a = build_setting_a(splits_fixture["trial_tables"], splits_fixture["target_index"])
    stim = pd.read_csv(splits_fixture["stim_csv"])
    shared = set(stim.loc[stim["shared1000"].astype(str).str.lower() == "true", "nsdId"].astype(int))
    assert not (set(train_a["nsd_id"].astype(int)) & shared)


def test_setting_b_subset_and_audit_disjoint(splits_fixture):
    train_a = build_setting_a(splits_fixture["trial_tables"], splits_fixture["target_index"])
    train_b = build_setting_b(
        splits_fixture["trial_tables"],
        splits_fixture["target_index"],
        splits_fixture["audit"],
    )
    assert len(train_b) < len(train_a)
    excl = {353830}
    hit = set(train_b["coco_image_id"].astype(int)) & excl
    assert not hit
    keys_a = set(zip(train_a["subject_id"], train_a["global_trial_index"]))
    keys_b = set(zip(train_b["subject_id"], train_b["global_trial_index"]))
    assert keys_b <= keys_a


def test_deterministic_parquet_bytes(splits_fixture, tmp_path):
    tables = splits_fixture["trial_tables"]
    target = splits_fixture["target_index"]
    train_a = build_setting_a(tables, target)
    train_b = build_setting_a(tables, target)
    p = tmp_path / "train.parquet"
    train_a.to_parquet(p, index=False)
    b1 = p.read_bytes()
    train_b.to_parquet(p, index=False)
    assert b1 == p.read_bytes()


def test_mirage_parity_fixture(splits_fixture):
    train_a = build_setting_a(splits_fixture["trial_tables"], splits_fixture["target_index"])
    parity = verify_mirage_train_parity(
        train_a, splits_fixture["stim_csv"], subjects=(1,)
    )
    assert parity["all_subjects_match"] is True
    assert mirage_train_trial_count(splits_fixture["stim_csv"], 1, 1) == 2


def test_setting_b_unavailable_on_pending_audit(splits_fixture):
    audit = json.loads(json.dumps(splits_fixture["audit"]))
    audit["clip_audit_status"] = "pending_weights"
    with pytest.raises(SettingBUnavailable):
        build_setting_b(
            splits_fixture["trial_tables"],
            splits_fixture["target_index"],
            audit,
        )


def test_setting_b_does_not_satisfy_mirage_parity(splits_fixture):
    train_b = build_setting_b(
        splits_fixture["trial_tables"],
        splits_fixture["target_index"],
        splits_fixture["audit"],
    )
    parity = verify_mirage_train_parity(
        train_b, splits_fixture["stim_csv"], subjects=(1, 3)
    )
    assert parity["all_subjects_match"] is False


def test_run_s4_setting_b_skips_mirage_parity(splits_fixture, monkeypatch, tmp_path):
    from argparse import Namespace

    from mirage_ablation.splits import cli

    parity_calls: list[int] = []

    def track_parity(*_args, **_kwargs):
        parity_calls.append(1)
        return {"all_subjects_match": False}

    monkeypatch.setattr(cli, "verify_mirage_train_parity", track_parity)
    monkeypatch.setattr(
        cli,
        "verify_manifest_hashes",
        lambda: {
            "nsd_imagery_test_manifest_v1.json": "a" * 64,
            "stimulus_overlap_audit.json": "b" * 64,
        },
    )
    monkeypatch.setenv("BETA_VERSION", "betas_fithrf_GLMdenoise_RR")
    monkeypatch.setattr(cli, "verify_upstream_stages", lambda _beta: [])
    monkeypatch.setattr(cli, "_load_manifest", lambda _p: splits_fixture["manifest"])
    monkeypatch.setattr(cli, "load_overlap_audit", lambda: splits_fixture["audit"])
    monkeypatch.setattr(cli, "load_trial_tables_from_s1", lambda: splits_fixture["trial_tables"])
    monkeypatch.setattr(cli, "build_target_index", lambda *_a, **_k: splits_fixture["target_index"])
    eval_stub = pd.DataFrame({"subject_id": [1], "stimulus_id": ["x"], "type": ["simple"], "imagery_mean_row": [0]})
    eval72 = pd.concat([eval_stub] * 72, ignore_index=True)
    monkeypatch.setattr(cli, "build_test_index", lambda *_a, **_k: eval72)
    monkeypatch.setattr(cli, "build_tune_imagery_index", lambda *_a, **_k: eval72)
    monkeypatch.setattr(cli, "write_split_outputs", lambda **_k: tmp_path)
    monkeypatch.setattr(cli, "write_run_record", lambda *_a, **_k: None)

    args = Namespace(setting="B", manifest=None, overwrite=True)
    assert cli.run_s4(args) == 0
    assert parity_calls == []

    parity_calls.clear()
    args_a = Namespace(setting="A", manifest=None, overwrite=True)
    monkeypatch.setattr(
        cli,
        "verify_mirage_train_parity",
        lambda *_a, **_k: parity_calls.append(1) or {"all_subjects_match": True},
    )
    assert cli.run_s4(args_a) == 0
    assert parity_calls == [1]