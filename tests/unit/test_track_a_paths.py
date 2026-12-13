"""Track A paths.yaml resolution."""

from pathlib import Path

from mirage_ablation.track_a.paths import load_track_a_paths


def test_load_track_a_paths_expands_scratch_and_subjects():
    paths = load_track_a_paths(
        scratch_root="/tmp/scratch-test",
        home_repo="/tmp/repo",
    )
    assert paths.scratch_root == Path("/tmp/scratch-test")
    assert paths.mirage_notebook_data_path == Path(
        "/tmp/scratch-test/data/mirage_dataset"
    )
    assert paths.gate_subjects == (1, 2, 5, 7)
    assert paths.stimulus_assets["repo_id"] == "reesekneeland/umn-imagery"