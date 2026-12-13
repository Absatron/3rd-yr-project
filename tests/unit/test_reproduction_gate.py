"""TA.5 gate math."""

from pathlib import Path

import pandas as pd

from evaluation.reproduction_gate import evaluate_table


def test_gate_passes_when_three_subjects_within_tolerance(tmp_path: Path):
    table = tmp_path / "reconstruction_table.csv"
    df = pd.DataFrame(
        {
            "subject": [1, 2, 5, 7],
            "PixCorr": [0.11, 0.10, 0.09, 0.50],
            "SSIM": [0.40, 0.41, 0.42, 0.10],
            "CLIP": [57.44, 57.45, 57.46, 40.0],
        }
    )
    df.to_csv(table, index=False)
    ref = Path("configs/track_a/gate_reference.yaml")
    report, code = evaluate_table(table, ref, min_subjects=3)
    assert report["metrics"]["pixcorr"]["status"] == "PASS"
    assert report["metrics"]["ssim"]["status"] == "PASS"
    assert report["metrics"]["clip_2wc"]["status"] == "PASS"
    assert report["overall"] == "PASS"
    assert code == 0


def test_gate_fails_when_metric_outside_tolerance(tmp_path: Path):
    table = tmp_path / "reconstruction_table.csv"
    df = pd.DataFrame(
        {
            "subj": [1, 2, 5, 7],
            "pixcorr": [0.20, 0.21, 0.22, 0.23],
        }
    )
    df.to_csv(table, index=False)
    ref = Path("configs/track_a/gate_reference.yaml")
    report, code = evaluate_table(table, ref, min_subjects=3)
    assert report["metrics"]["pixcorr"]["status"] == "FAIL"
    assert report["overall"] == "FAIL"
    assert code == 1