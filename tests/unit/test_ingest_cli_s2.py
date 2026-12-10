"""End-to-end S2 CLI tests on synthetic fixtures (T-023)."""

from __future__ import annotations

import hashlib
import shutil
from pathlib import Path

import h5py
import pytest
import yaml

from mirage_ablation.config.paths import betas_dir, betas_masked_dir
from mirage_ablation.ingest.cli import main
from mirage_ablation.ingest.s1_run import resolve_s1_paths
from test_ingest_cli_s1 import s1_layout


@pytest.fixture
def s2_ready_layout(s1_layout, monkeypatch):
    monkeypatch.setenv("MIRAGE_ABLATION_REPO", str(s1_layout))
    monkeypatch.setenv("MIRAGE_ABLATION_DATA_ROOT", str(s1_layout / "data"))
    monkeypatch.setenv("MIRAGE_ABLATION_RUNS_ROOT", str(s1_layout / "runs"))
    manifest = s1_layout / "manifests" / "nsd_imagery_test_manifest_v1.json"
    code = main(
        [
            "--stage",
            "S1",
            "--manifest",
            str(manifest),
            "--subject",
            "1",
            "--beta-version",
            "betas_fithrf",
            "--sessions",
            "1-1",
            "--overwrite",
        ]
    )
    assert code == 0
    smoke = resolve_s1_paths(1, smoke=True)
    prod = resolve_s1_paths(1, smoke=False)
    prod.out_dir.mkdir(parents=True, exist_ok=True)
    for name in (
        "perception.h5",
        "imagery.h5",
        "perception_trials.parquet",
        "imagery_trials.parquet",
        "mask.npz",
    ):
        shutil.copy2(smoke.out_dir / name, prod.out_dir / name)
    return s1_layout


def test_s2_end_to_end_setting_a(s2_ready_layout):
    manifest = s2_ready_layout / "manifests" / "nsd_imagery_test_manifest_v1.json"
    code = main(
        [
            "--stage",
            "S2",
            "--manifest",
            str(manifest),
            "--subject",
            "1",
            "--beta-version",
            "betas_fithrf",
            "--norm-setting",
            "A",
            "--overwrite",
        ]
    )
    assert code == 0
    out = betas_masked_dir(1)
    assert (out / "perception_z_setting_a.h5").is_file()
    assert (out / "imagery_z.h5").is_file()


def test_s2_setting_b_exits_on_pending_audit(s2_ready_layout):
    manifest = s2_ready_layout / "manifests" / "nsd_imagery_test_manifest_v1.json"
    code = main(
        [
            "--stage",
            "S2",
            "--manifest",
            str(manifest),
            "--subject",
            "1",
            "--beta-version",
            "betas_fithrf",
            "--norm-setting",
            "B",
            "--overwrite",
        ]
    )
    assert code != 0


def test_s2_setting_b_message(tmp_path, monkeypatch, capsys):
    """CLI stderr mentions SettingBUnavailable under frozen audit."""
    root = tmp_path
    monkeypatch.setenv("MIRAGE_ABLATION_REPO", str(root))
    monkeypatch.setenv("MIRAGE_ABLATION_DATA_ROOT", str(root / "data"))
    monkeypatch.setenv("MIRAGE_ABLATION_RUNS_ROOT", str(root / "runs"))
    manifest_src = Path(__file__).resolve().parents[2] / "manifests"
    (root / "manifests").mkdir()
    for name in ("nsd_imagery_test_manifest_v1.json", "stimulus_overlap_audit.json"):
        shutil.copy(manifest_src / name, root / "manifests" / name)
        digest = hashlib.sha256((root / "manifests" / name).read_bytes()).hexdigest()
        (root / "manifests" / f"{name}.sha256").write_text(f"{digest}  {name}\n")
    reg = yaml.safe_load(
        (Path(__file__).resolve().parents[2] / "runs" / "registry.yaml").read_text()
    )
    reg["provenance"]["manifest_sha256"] = hashlib.sha256(
        (root / "manifests" / "nsd_imagery_test_manifest_v1.json").read_bytes()
    ).hexdigest()
    reg["provenance"]["audit_sha256"] = hashlib.sha256(
        (root / "manifests" / "stimulus_overlap_audit.json").read_bytes()
    ).hexdigest()
    (root / "runs").mkdir()
    (root / "runs" / "registry.yaml").write_text(yaml.dump(reg))

    s1 = betas_dir(1)
    s1.mkdir(parents=True)
    for name in ("perception.h5", "imagery.h5"):
        with h5py.File(s1 / name, "w") as f:
            ds = f.create_dataset("betas", data=[[0.0]])
            ds.attrs["beta_version"] = "betas_fithrf"
            if name == "perception.h5":
                ds.attrs["n_sessions"] = 1
    import pandas as pd

    pd.DataFrame(
        {
            "subject_id": [1],
            "shared1000": [False],
            "coco_image_id": [1],
            "global_trial_index": [0],
        }
    ).to_parquet(s1 / "perception_trials.parquet")
    pd.DataFrame(
        {
            "subject_id": [1],
            "beta_index": [0],
            "run_label": ["imgA_1"],
            "run_type": ["imagery"],
            "stimulus_id": ["complex_nsd00000"],
        }
    ).to_parquet(s1 / "imagery_trials.parquet")

    code = main(
        [
            "--stage",
            "S2",
            "--manifest",
            str(root / "manifests" / "nsd_imagery_test_manifest_v1.json"),
            "--subject",
            "1",
            "--beta-version",
            "betas_fithrf",
            "--norm-setting",
            "B",
            "--overwrite",
        ]
    )
    assert code == 1
    assert "SettingBUnavailable" in capsys.readouterr().err