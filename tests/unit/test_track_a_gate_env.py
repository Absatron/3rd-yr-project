"""B16: Track A gate env contract and notebook argv builder."""

from __future__ import annotations

import os
from pathlib import Path
from unittest import mock

import pytest

from mirage_ablation.track_a.gate_env import apply_gate_pythonpath, compose_pythonpath, gate_pythonpath_entries
from mirage_ablation.track_a.notebook_runner import (
    NOTEBOOK_SMOKE_STOP_CELL,
    build_jupyter_args,
    load_gate_run,
    patch_interactive_cell,
    prepare_notebook_copy,
)
from mirage_ablation.track_a.paths import load_track_a_paths


def test_gate_pythonpath_includes_repo_and_mirage_src(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    mirage = repo / "third_party" / "MIRAGE" / "src"
    mirage.mkdir(parents=True)
    entries = gate_pythonpath_entries(home_repo=repo, mirage_src=mirage)
    assert str(repo.resolve()) in entries
    assert str(mirage.resolve()) in entries
    pp = compose_pythonpath(home_repo=repo, mirage_src=mirage)
    assert str(repo.resolve()) in pp.split(os.pathsep)


def test_apply_gate_pythonpath_prefixes_repo() -> None:
    paths = load_track_a_paths(scratch_root="/tmp/scratch-ta", home_repo="/tmp/repo-ta")
    env = apply_gate_pythonpath({}, paths=paths)
    head = env["PYTHONPATH"].split(os.pathsep)[0]
    assert Path(head) == paths.home_repo.resolve()


def test_build_jupyter_args_train_matches_gate_config() -> None:
    cfg_path = Path("configs/track_a/gate_run.yaml")
    gate_run = load_gate_run(cfg_path)
    paths = load_track_a_paths(scratch_root="/tmp/scratch-ta", home_repo=Path(".").resolve())
    args = build_jupyter_args("train", subj=1, paths=paths, gate_run=gate_run)
    assert "--subj=1" in args
    assert "--batch_size" not in args
    assert "--num_sessions=40" in args
    assert "--dual_guidance" in args
    assert "medium" in args or "--caption_type" in args
    assert str(paths.mirage_notebook_data_path) in args


def test_patch_interactive_cell_rewrites_jupyter_args() -> None:
    src = (
        'model_name = "old"\n'
        'jupyter_args = f"--data_path=../dataset/ \\\n"\n'
        "    f\"--subj=1\"\n"
    )
    out = patch_interactive_cell(
        src,
        model_name="s12_subj01_test",
        jupyter_args="--data_path=/x --subj=1",
    )
    assert 'model_name = "s12_subj01_test"' in out
    assert 'jupyter_args = "--data_path=/x --subj=1"' in out


def test_prepare_notebook_copy_on_vendored_train() -> None:
    nb = Path("track_a/Train.ipynb")
    if not nb.is_file():
        pytest.skip("vendored Train.ipynb not present")
    tmp = prepare_notebook_copy(
        nb,
        model_name="s12_subj01_40sess_combined",
        jupyter_args="--data_path=/data/mirage_dataset --subj=1",
    )
    try:
        text = tmp.read_text()
        assert "s12_subj01_40sess_combined" in text
        assert "/data/mirage_dataset" in text
    finally:
        tmp.unlink(missing_ok=True)


def test_smoke_stop_cells_documented() -> None:
    # Abdullah 2026-12-14: serial smoke through load_nsd + git cell (before coco/GPU embedder).
    assert NOTEBOOK_SMOKE_STOP_CELL["train"] == 8
    assert NOTEBOOK_SMOKE_STOP_CELL["inference"] == 2
    assert NOTEBOOK_SMOKE_STOP_CELL["eval"] == 2


def test_papermill_cli_importable_with_gate_pythonpath() -> None:
    paths = load_track_a_paths(scratch_root="/tmp/s", home_repo=Path(".").resolve())
    env = apply_gate_pythonpath({}, paths=paths)
    with mock.patch.dict(os.environ, env, clear=False):
        import importlib

        mod = importlib.import_module("mirage_ablation.track_a.papermill_cli")
        assert callable(mod.main)