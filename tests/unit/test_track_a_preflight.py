"""Track A preflight cache_dir contract (R2 — 2026-12-14 policy)."""

from __future__ import annotations

from pathlib import Path

from mirage_ablation.track_a.materialise import TRACK_A_CACHE_WEIGHT_FILES
from mirage_ablation.track_a.paths import TrackAPaths
from mirage_ablation.track_a.preflight import run_preflight


def _paths(scratch: Path) -> TrackAPaths:
    return TrackAPaths(
        schema_version="test",
        scratch_root=scratch,
        home_repo=scratch / "repo",
        processed_root=scratch / "processed",
        mirage_notebook_data_path=scratch / "mirage_dataset",
        reproduction_gate_root=scratch / "gate",
        repo_relative_gate_root=Path("runs/track_a_gate"),
        mirage_src=scratch / "repo" / "third_party" / "MIRAGE" / "src",
        stable_cascade=scratch / "repo" / "third_party" / "StableCascade",
        track_a_env=scratch / "envs" / "track_a",
        gate_subjects=(1,),
        manifest_hashes={},
        stimulus_assets={},
    )


def _touch_tree(paths: TrackAPaths) -> None:
    root = paths.mirage_notebook_data_path
    root.mkdir(parents=True, exist_ok=True)
    (root / "coco_images_224_float16.hdf5").touch()
    csv = root / "nsddata" / "experiments" / "nsd"
    csv.mkdir(parents=True)
    (csv / "nsd_stim_info_merged.csv").touch()
    (root / "preprocessed_data" / "mid_length_captions_73K.npy").parent.mkdir(
        parents=True, exist_ok=True
    )
    (root / "preprocessed_data" / "mid_length_captions_73K.npy").touch()
    stim = root / "nsddata_stimuli" / "stimuli"
    stim.mkdir(parents=True)
    (stim / "nsdimagery_stimuli.pkl3").touch()
    (stim / "imagery_stimuli_18.pt").touch()
    (root / "betas_all_subj01_fp32_renorm.hdf5").touch()
    subj = root / "preprocessed_data" / "subject1"
    subj.mkdir(parents=True)
    (subj / "nsd_imagery.pt").touch()


def test_preflight_blocks_missing_cache_weights(tmp_path: Path) -> None:
    paths = _paths(tmp_path)
    _touch_tree(paths)
    result = run_preflight(paths)
    assert not result.passed
    assert any("effnet_encoder.safetensors" in b for b in result.blockers)


def test_preflight_passes_when_cache_weights_present(tmp_path: Path) -> None:
    paths = _paths(tmp_path)
    _touch_tree(paths)
    cache = paths.scratch_root / "cache" / "track_a"
    cache.mkdir(parents=True)
    for name in TRACK_A_CACHE_WEIGHT_FILES:
        (cache / name).touch()
    result = run_preflight(paths)
    assert result.passed