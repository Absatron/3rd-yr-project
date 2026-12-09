"""Unit tests for NSD-Imagery trial builder (T-011, 720 beta rows)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
from scipy.io import loadmat, savemat

from mirage_ablation.config.schema import NsdImageryTestManifest
from mirage_ablation.ingest.imagery_design import design_trial_count, load_run_dm
from mirage_ablation.ingest.imagery_trials import UnknownLetterCueError, build_imagery_trials


def _valid_manifest() -> NsdImageryTestManifest:
    from mirage_ablation.config.paths import manifests_dir

    path = manifests_dir() / "nsd_imagery_test_manifest_v1.json"
    if not path.is_file():
        pytest.skip("manifest not in repo")
    return NsdImageryTestManifest.model_validate_json(path.read_text())


def _cues_for_block(manifest: NsdImageryTestManifest, stim_set: str) -> list[str]:
    type_map = {"A": "simple", "B": "complex", "C": "conceptual"}
    stype = type_map[stim_set]
    return [s.letter_cue for s in manifest.imagery_stimuli if s.type == stype]


@pytest.fixture
def design_dir(tmp_path, release_imagery_design):
    release_imagery_design(tmp_path)
    return tmp_path


def _build(design_dir: Path):
    return build_imagery_trials(1, design_dir, design_dir / "cue_pair_list.xlsx", _valid_manifest())


def test_twelve_run_blocks_and_sixteen_imagery_reps(design_dir):
    df = _build(design_dir)
    assert len(df) == design_trial_count(design_dir) == 720
    assert df["beta_index"].tolist() == list(range(720))
    runs = list(df.groupby("run_label", sort=False))
    assert [(label, len(grp)) for label, grp in runs] == [
        ("visA", 48), ("attA", 96), ("imgA_1", 48),
        ("visB", 48), ("attB", 96), ("imgB_1", 48),
        ("visC", 48), ("attC", 96), ("imgC_1", 48),
        ("imgA_2", 48), ("imgB_2", 48), ("imgC_2", 48),
    ]
    for _, grp in runs:
        assert grp["trial_in_run"].tolist() == list(range(1, len(grp) + 1))
    assert df.loc[:5, "letter_cue"].tolist() == ["L", "V", "H", "R", "E", "P"]
    assert df.loc[48:51, "letter_cue"].tolist() == ["L", "L", "V", "V"]
    assert df.loc[144:149, "letter_cue"].tolist() == ["L", "V", "H", "R", "E", "P"]
    assert df[df["run_type"] == "attention"]["stimulus_id"].isna().all()

    imagery = df[df["run_type"] == "imagery"]
    assert imagery.groupby("stimulus_id").size().to_dict() == {
        s.stimulus_id: 16 for s in _valid_manifest().imagery_stimuli
    }
    assert (imagery.groupby(["stimulus_id", "run_label"]).size() == 8).all()
    vision = df[df["run_type"] == "vision"]
    assert vision.groupby("stimulus_id").size().to_dict() == {
        s.stimulus_id: 8 for s in _valid_manifest().imagery_stimuli
    }


def test_condit_list_matrix_rows_match_columns(tmp_path):
    manifest = _valid_manifest()
    cues = _cues_for_block(manifest, "A")
    savemat(
        tmp_path / "visA_dm.mat",
        {
            "dm": np.ones((240, 12), dtype=np.float64),
            "condit_list": np.array([[c, "1"] for c in cues] + [[c, "0"] for c in cues], dtype=object),
        },
    )
    block = load_run_dm(tmp_path, "visA")
    assert len(block.condit_list) == 12
    assert block.condit_list[0] == cues[0].upper()


def test_unknown_cue_raises(design_dir):
    bad = design_dir / "visA_dm.mat"
    data = loadmat(bad, simplify_cells=True)
    data["condit_list"][2, 0] = "Q"
    savemat(bad, {"dm": data["dm"], "condit_list": data["condit_list"]})
    with pytest.raises(UnknownLetterCueError, match="Q.*visA"):
        _build(design_dir)


def test_rejects_glmsingle_cue_mismatch_without_count_change(design_dir):
    path = design_dir / "designmatrixGLMsingle.mat"
    data = loadmat(path)
    first_run = data["stimulus"][0, 0]
    first_run[12, 2] = 0
    first_run[12, 3] = 1
    savemat(path, {"stimulus": data["stimulus"]})
    with pytest.raises(ValueError, match="visA: GLMsingle conditions do not match"):
        design_trial_count(design_dir)


def test_rejects_pair_list_target_mismatch(design_dir):
    path = design_dir / "A_pair_list.mat"
    data = loadmat(path, simplify_cells=True)
    data["pair_list"][0, 1] = "wrong-target.png"
    savemat(path, {"pair_list": data["pair_list"]})
    with pytest.raises(ValueError, match="A_pair_list.mat: .*target mismatch"):
        _build(design_dir)
