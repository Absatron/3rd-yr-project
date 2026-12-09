"""NSD-Imagery trial table aligned to 720 GLMsingle beta rows."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from mirage_ablation.config.schema import NsdImageryTestManifest
from mirage_ablation.ingest.imagery_design import RUN_BLOCK_SPECS, load_run_event_cues
from mirage_ablation.ingest.mat_io import load_mat
from mirage_ablation.s0.catalogue import _read_xlsx_rows

STIMULUS_SETS = {"simple": "A", "complex": "B", "conceptual": "C"}


class UnknownLetterCueError(ValueError):
    """Cue letter cannot be mapped to the frozen manifest."""


def build_imagery_trials(
    subject: int,
    design_dir: Path,
    cue_xlsx: Path,
    manifest: NsdImageryTestManifest,
) -> pd.DataFrame:
    stimuli = {(STIMULUS_SETS[s.type], s.letter_cue.upper()): s for s in manifest.imagery_stimuli}
    targets = {key: stimulus.target_label for key, stimulus in stimuli.items()}
    _crosscheck_cue_sources(design_dir, cue_xlsx, targets)

    runs = load_run_event_cues(design_dir)
    rows: list[dict[str, object]] = []
    for (run_label, run_type, stim_set), cues in zip(RUN_BLOCK_SPECS, runs, strict=True):
        for trial_in_run, cue in enumerate(cues, start=1):
            try:
                stimulus = stimuli[stim_set, cue]
            except KeyError as exc:
                raise UnknownLetterCueError(
                    f"unknown letter cue {cue!r} in {run_label}_dm at trial {trial_in_run}"
                ) from exc
            rows.append(
                {
                    "subject_id": np.int8(subject),
                    "beta_index": np.int16(len(rows)),
                    "run_label": run_label,
                    "run_type": run_type,
                    "stim_set": stim_set,
                    "trial_in_run": np.int16(trial_in_run),
                    "letter_cue": cue,
                    "stimulus_id": None if run_type == "attention" else stimulus.stimulus_id,
                }
            )
    return pd.DataFrame(rows)


def _crosscheck_cue_sources(
    design_dir: Path, cue_xlsx: Path, targets: dict[tuple[str, str], str]
) -> None:
    def check(path: Path, rows: list[tuple[str, str, str]], expected: dict[tuple[str, str], str]) -> None:
        seen = set()
        for stim_set, target, cue in rows:
            key = stim_set, cue.strip().upper()
            if key not in expected:
                raise UnknownLetterCueError(f"{path.name}: cue {key} absent from manifest")
            if key in seen or target != expected[key]:
                raise ValueError(f"{path.name}: duplicate cue or target mismatch for {key}")
            seen.add(key)
        if seen != expected.keys():
            raise ValueError(f"{path.name}: missing manifest cues {sorted(expected.keys() - seen)}")

    rows = _read_xlsx_rows(cue_xlsx)
    if not rows or rows[0] != ["stim_set", "target", "cue"]:
        raise ValueError(f"unexpected cue header in {cue_xlsx}")
    check(cue_xlsx, [(stim_set, target, cue) for stim_set, target, cue in rows[1:]], targets)
    for stim_set in STIMULUS_SETS.values():
        path = design_dir / f"{stim_set}_pair_list.mat"
        pairs = load_mat(path)["pair_list"]
        check(
            path,
            [(stim_set, target, cue) for _, target, cue in pairs],
            {key: target for key, target in targets.items() if key[0] == stim_set},
        )
