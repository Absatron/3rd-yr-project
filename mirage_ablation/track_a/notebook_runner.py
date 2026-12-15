"""Build papermill args and ephemeral notebook copies for Track A gate notebooks."""

from __future__ import annotations

import json
import re
import tempfile
from pathlib import Path
from typing import Any

import yaml

from mirage_ablation.track_a.paths import TrackAPaths, load_track_a_paths

# Last cell index (inclusive) for runtime smoke on serial (no CUDA init before cell 12).
# Train: cells 5–8 load_nsd + optional git features (device=cuda set at cell 4 but unused until SC_Reconstructor).
NOTEBOOK_SMOKE_STOP_CELL: dict[str, int] = {
    "train": 8,
    "inference": 2,
    "eval": 2,
}

NOTEBOOK_VENDORED_PATH: dict[str, tuple[str, ...]] = {
    "train": ("track_a", "Train.ipynb"),
    "inference": ("track_a", "recon_inference_mi.ipynb"),
    "eval": ("track_a", "final_evaluations_multi_mi.ipynb"),
}


def model_name_from_template(template: str, subj: int) -> str:
    return template.format(subj=subj)


def sessions_for_subject(subj: int) -> int:
    return {1: 40, 2: 40, 5: 40, 7: 40}.get(subj, 40)


def load_gate_run(config: Path) -> dict[str, Any]:
    return yaml.safe_load(config.read_text())


def notebook_path(stage: str, *, paths: TrackAPaths) -> Path:
    rel = NOTEBOOK_VENDORED_PATH[stage]
    return paths.home_repo.joinpath(*rel)


def build_jupyter_args(
    stage: str,
    *,
    subj: int,
    paths: TrackAPaths,
    gate_run: dict[str, Any],
) -> str:
    data_path = str(paths.mirage_notebook_data_path)
    cache_dir = str(paths.scratch_root / "cache/track_a")
    train_cfg = gate_run.get("train", {})
    model_name = model_name_from_template(
        train_cfg.get("model_name_template", "s12_subj{subj:02d}"),
        subj,
    )

    if stage == "train":
        sessions = sessions_for_subject(subj)
        # Train.ipynb @ D7: argparse has no --batch_size / --multi_subject (legacy jupyter_args only).
        return (
            f"--data_path={data_path} "
            f"--cache_dir={cache_dir} "
            f"--model_name={model_name} "
            f"--subj={subj} --num_sessions={sessions} "
            f"--dual_guidance --prompt_recon "
            f"--caption_type {train_cfg.get('caption_type', 'medium')}"
        )
    if stage == "inference":
        mode = gate_run.get("inference", {}).get("mode", "imagery")
        return (
            f"--data_path={data_path} "
            f"--cache_dir={cache_dir} "
            f"--model_name={model_name} "
            f"--subj={subj} "
            f"--mode {mode}"
        )
    ev = gate_run.get("eval", {})
    mode = ev.get("mode", "imagery")
    recons = f"evals/{model_name}/{model_name}_all_recons_{mode}.pt"
    return (
        f"--model_name={model_name} "
        f"--subj={subj} "
        f"--data_path={data_path} "
        f"--cache_dir={cache_dir} "
        f"--all_recons_path={recons} "
        f"--mode {mode} "
        f"--criteria={ev.get('criteria', 'all')} "
        f"--imagery_data_path={data_path}"
    )


def patch_interactive_cell(source: str, *, model_name: str, jupyter_args: str) -> str:
    source = re.sub(
        r'model_name\s*=\s*"[^"]*"',
        f'model_name = "{model_name}"',
        source,
        count=1,
    )
    escaped = jupyter_args.replace("\\", "\\\\").replace('"', '\\"')
    source = re.sub(
        r'jupyter_args\s*=\s*f"[^"]*"(?:\s*\\\s*\n\s*"[^"]*")*',
        f'jupyter_args = "{escaped}"',
        source,
        count=1,
        flags=re.DOTALL,
    )
    return source


def prepare_notebook_copy(
    src: Path,
    *,
    model_name: str,
    jupyter_args: str,
) -> Path:
    nb = json.loads(src.read_text())
    for cell in nb.get("cells", []):
        if cell.get("cell_type") != "code":
            continue
        text = "".join(cell.get("source", []))
        if "jupyter_args" in text and "utils.is_interactive()" in text:
            patched = patch_interactive_cell(
                text,
                model_name=model_name,
                jupyter_args=jupyter_args,
            )
            cell["source"] = [line + "\n" for line in patched.splitlines(keepends=False)]
            if patched.endswith("\n"):
                cell["source"][-1] = cell["source"][-1].rstrip("\n") + "\n"
            break
    else:
        raise RuntimeError(f"could not locate interactive config cell in {src}")
    handle = tempfile.NamedTemporaryFile(
        mode="w",
        suffix=".ipynb",
        delete=False,
        encoding="utf-8",
    )
    json.dump(nb, handle, indent=1)
    handle.close()
    return Path(handle.name)


def prepare_stage_notebook(
    stage: str,
    *,
    subj: int,
    config_path: Path | None = None,
    paths: TrackAPaths | None = None,
) -> tuple[Path, str, str, TrackAPaths]:
    """Return (tmp_nb, model_name, jupyter_args, paths)."""
    p = paths or load_track_a_paths()
    cfg_path = config_path or (p.home_repo / "configs/track_a/gate_run.yaml")
    gate_run = load_gate_run(cfg_path)
    src = notebook_path(stage, paths=p)
    if not src.is_file():
        raise FileNotFoundError(src)
    train_cfg = gate_run.get("train", {})
    model_name = model_name_from_template(
        train_cfg.get("model_name_template", "s12_subj{subj:02d}"),
        subj,
    )
    jupyter_args = build_jupyter_args(stage, subj=subj, paths=p, gate_run=gate_run)
    tmp = prepare_notebook_copy(src, model_name=model_name, jupyter_args=jupyter_args)
    return tmp, model_name, jupyter_args, p