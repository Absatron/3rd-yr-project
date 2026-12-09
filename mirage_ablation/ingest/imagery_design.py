"""NSD-Imagery GLMsingle design blocks (720 beta rows)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from mirage_ablation.ingest.mat_io import load_mat

# Session order of the 12 cells in the released designmatrixGLMsingle.mat.
RUN_BLOCK_SPECS: tuple[tuple[str, str, str], ...] = (
    ("visA", "vision", "A"),
    ("attA", "attention", "A"),
    ("imgA_1", "imagery", "A"),
    ("visB", "vision", "B"),
    ("attB", "attention", "B"),
    ("imgB_1", "imagery", "B"),
    ("visC", "vision", "C"),
    ("attC", "attention", "C"),
    ("imgC_1", "imagery", "C"),
    ("imgA_2", "imagery", "A"),
    ("imgB_2", "imagery", "B"),
    ("imgC_2", "imagery", "C"),
)

GLMSINGLE_DESIGN = "designmatrixGLMsingle.mat"


@dataclass(frozen=True)
class DesignMatrix:
    dm: np.ndarray
    condit_list: list[str]


def load_run_dm(design_dir: Path, run_label: str) -> DesignMatrix:
    path = design_dir / f"{run_label}_dm.mat"
    data = load_mat(path)
    if "dm" not in data:
        raise KeyError(f"dm missing in {path}")
    dm = np.asarray(data["dm"])
    raw_list = data.get("condit_list")
    if raw_list is None:
        raise KeyError(f"condit_list missing in {path}")
    condit_list = _normalize_condit_list(raw_list, _condit_cols(raw_list, dm), path)
    if dm.ndim == 1:
        if dm.size == 0:
            dm = np.zeros((0, len(condit_list)))
        else:
            raise ValueError(f"expected 2D dm in {path}, got {dm.shape}")
    elif dm.ndim != 2:
        raise ValueError(f"expected 2D dm in {path}, got {dm.shape}")
    if dm.shape[1] != len(condit_list):
        raise ValueError(
            f"condit_list length {len(condit_list)} != dm columns {dm.shape[1]} in {path}"
        )
    return DesignMatrix(dm=dm, condit_list=condit_list)


def _condit_cols(raw_list: object, dm: np.ndarray) -> int:
    if dm.ndim == 2:
        return dm.shape[1]
    arr = np.asarray(raw_list, dtype=object)
    return int(arr.reshape(-1).size)


def load_run_event_cues(design_dir: Path) -> list[list[str]]:
    """Return each run's cues in GLMsingle beta-row order."""
    path = design_dir / GLMSINGLE_DESIGN
    cells = np.asarray(load_mat(path)["stimulus"], dtype=object)
    if cells.shape != (len(RUN_BLOCK_SPECS),):
        raise ValueError(f"expected {len(RUN_BLOCK_SPECS)} stimulus cells in {path}, got {cells.shape}")

    runs = []
    for (run_label, run_type, stim_set), cell in zip(RUN_BLOCK_SPECS, cells, strict=True):
        block = load_run_dm(design_dir, run_label)
        glm = np.asarray(cell)
        if glm.shape != (block.dm.shape[0], 36):
            raise ValueError(f"{run_label}: incompatible GLMsingle and run dm shapes: {glm.shape}, {block.dm.shape}")

        # Per-run dms also mark within-trial TRs. Only GLMsingle marks beta onsets.
        onsets, glm_cols = np.nonzero(glm)
        expected = 96 if run_type == "attention" else 48
        if onsets.size != expected or np.unique(onsets).size != expected:
            raise ValueError(f"{run_label}: expected {expected} single-event GLMsingle onsets")
        hit_rows, run_cols = np.nonzero(block.dm[onsets, :])
        if not np.array_equal(hit_rows, np.arange(expected)):
            raise ValueError(f"{run_label}: expected one run dm condition at each GLMsingle onset")

        # GLMsingle merges the behavioral response columns that encode the same cue.
        if run_type == "vision":
            expected_cols = run_cols % 6
        elif run_type == "attention":
            expected_cols = np.where(run_cols < 12, 12, 6) + run_cols % 6
        else:
            expected_cols = 18 + 6 * "ABC".index(stim_set) + run_cols
        if not np.array_equal(glm_cols, expected_cols):
            raise ValueError(f"{run_label}: GLMsingle conditions do not match run dm at beta onsets")
        runs.append([block.condit_list[col] for col in run_cols])
    return runs


def design_trial_count(design_dir: Path) -> int | None:
    if not (design_dir / GLMSINGLE_DESIGN).is_file():
        return None
    return sum(len(cues) for cues in load_run_event_cues(design_dir))


def _normalize_condit_list(raw: object, n_cols: int, path: Path) -> list[str]:
    if raw is None:
        raise KeyError(f"condit_list missing in {path}")
    arr = np.asarray(raw, dtype=object)
    items: list[object]
    if arr.ndim == 2 and arr.shape[0] == n_cols:
        items = [arr[i, 0] for i in range(n_cols)]
    elif arr.ndim == 2 and arr.shape[1] == n_cols:
        items = [arr[0, i] for i in range(n_cols)]
    elif arr.ndim == 1 and arr.size == n_cols:
        items = list(arr)
    elif arr.ndim == 0:
        items = [arr.item()]
    else:
        flat = arr.reshape(-1)
        if flat.size != n_cols:
            raise ValueError(
                f"condit_list shape {arr.shape} does not match dm columns {n_cols} in {path}"
            )
        items = list(flat)
    if len(items) != n_cols:
        raise ValueError(
            f"condit_list length {len(items)} != dm columns {n_cols} in {path}"
        )
    return [_condit_entry_to_cue(x) for x in items]


def _condit_entry_to_cue(entry: object) -> str:
    if entry is None:
        raise ValueError("empty condit_list entry")
    if isinstance(entry, np.ndarray):
        flat = entry.reshape(-1)
        if flat.size == 0:
            raise ValueError("empty condit_list entry")
        entry = flat[0]
    if isinstance(entry, bytes):
        text = entry.decode("utf-8", errors="replace")
    elif isinstance(entry, str):
        text = entry
    elif isinstance(entry, float) and np.isnan(entry):
        raise ValueError("condit_list cue is NaN")
    else:
        text = str(entry).strip()
    text = text.strip()
    if not text or text.lower() == "nan":
        raise ValueError("empty condit_list string")
    return text[0].upper()
