"""TA.4 → TA.5 metrics bridge."""

from pathlib import Path

import pandas as pd

_REPO_ROOT = Path(__file__).resolve().parents[2]
import yaml

from evaluation.reproduction_gate import evaluate_table
from mirage_ablation.track_a.metrics_aggregate import (
    aggregate_all_subjects,
    aggregate_subject,
    mean_gate_metrics,
    mirage_metrics_tsv_path,
    upsert_subject_row,
)
from mirage_ablation.track_a.paths import load_track_a_paths


def _write_tsv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(path, sep="\t", index=False)


def test_mean_gate_metrics_matches_mirage_notebook_average():
    df = pd.DataFrame(
        {
            "sample": [0, 1, 0, 1],
            "repetition": [0, 0, 1, 1],
            "PixCorr": [0.10, 0.12, 0.08, 0.10],
            "SSIM": [0.40, 0.42, 0.38, 0.40],
            "CLIP": [57.0, 58.0, 56.0, 57.0],
            "AlexNet(2)": [1.0, 1.0, 1.0, 1.0],
        }
    )
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
    df = df.rename(columns={"pixcorr": "PixCorr", "ssim": "SSIM", "clip": "CLIP"})
    means = mean_gate_metrics(df)
    assert means["PixCorr"] == 0.10
    assert means["SSIM"] == 0.40
    assert means["CLIP"] == 57.0


def test_aggregate_subject_writes_contract_csv(tmp_path: Path, monkeypatch):
    paths = load_track_a_paths(scratch_root=tmp_path / "scratch", home_repo=tmp_path / "repo")
    mirage_src = paths.mirage_src
    monkeypatch.chdir(tmp_path)
    gate_cfg = tmp_path / "gate_run.yaml"
    gate_cfg.write_text(
        yaml.safe_dump(
            {
                "subjects": [1],
                "train": {"model_name_template": "s12_subj{subj:02d}_40sess_combined"},
                "eval": {"mode": "imagery"},
            }
        )
    )
    model = "s12_subj01_40sess_combined"
    tsv = mirage_metrics_tsv_path(mirage_src / "tables", model_name=model, mode="imagery")
    _write_tsv(
        tsv,
        [
            {
                "sample": 0,
                "repetition": 0,
                "PixCorr": 0.104,
                "SSIM": 0.398,
                "CLIP": 57.46,
            },
            {
                "sample": 1,
                "repetition": 0,
                "PixCorr": 0.104,
                "SSIM": 0.398,
                "CLIP": 57.46,
            },
        ],
    )
    out = aggregate_subject(1, paths=paths, gate_run=gate_cfg)
    table = pd.read_csv(out)
    assert list(table.columns) == ["subject", "PixCorr", "SSIM", "CLIP"]
    assert table.loc[0, "subject"] == 1
    assert table.loc[0, "PixCorr"] == 0.104
    ref = _REPO_ROOT / "configs/track_a/gate_reference.yaml"
    report, code = evaluate_table(out, ref, min_subjects=1)
    assert report["overall"] == "PASS"
    assert code == 0


def test_upsert_replaces_existing_subject_row(tmp_path: Path):
    table = tmp_path / "reconstruction_table.csv"
    upsert_subject_row(
        table,
        subject=1,
        metrics={"PixCorr": 0.1, "SSIM": 0.4, "CLIP": 57.0},
    )
    upsert_subject_row(
        table,
        subject=1,
        metrics={"PixCorr": 0.11, "SSIM": 0.41, "CLIP": 57.5},
    )
    df = pd.read_csv(table)
    assert len(df) == 1
    assert df.loc[0, "PixCorr"] == 0.11


def test_aggregate_all_subjects_merges_rows(tmp_path: Path, monkeypatch):
    paths = load_track_a_paths(scratch_root=tmp_path / "scratch", home_repo=tmp_path / "repo")
    mirage_src = paths.mirage_src
    monkeypatch.chdir(tmp_path)
    gate_cfg = tmp_path / "gate_run.yaml"
    gate_cfg.write_text(
        yaml.safe_dump(
            {
                "subjects": [1, 2],
                "train": {"model_name_template": "s12_subj{subj:02d}_40sess_combined"},
                "eval": {"mode": "imagery"},
            }
        )
    )
    for subj, pix in ((1, 0.10), (2, 0.11)):
        model = f"s12_subj{subj:02d}_40sess_combined"
        tsv = mirage_metrics_tsv_path(mirage_src / "tables", model_name=model, mode="imagery")
        _write_tsv(
            tsv,
            [
                {
                    "sample": 0,
                    "repetition": 0,
                    "PixCorr": pix,
                    "SSIM": 0.40,
                    "CLIP": 57.46,
                }
            ],
        )
    out = aggregate_all_subjects(paths=paths, gate_run=gate_cfg)
    df = pd.read_csv(out)
    assert sorted(df["subject"].tolist()) == [1, 2]