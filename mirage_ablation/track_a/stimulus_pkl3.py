"""Build MIRAGE-compatible nsdimagery_stimuli.pkl3 from official NSD-Imagery trial tables."""

from __future__ import annotations

import pickle
from pathlib import Path

import numpy as np
import pandas as pd

from mirage_ablation.config.paths import raw_nsd_imagery_dir
from mirage_ablation.config.schema import NsdImageryTestManifest
from mirage_ablation.ingest.imagery_trials import build_imagery_trials


def build_imagery_stimulus_dict(
    trials: pd.DataFrame,
    manifest: NsdImageryTestManifest,
) -> dict[str, object]:
    if len(trials) != 720:
        raise ValueError(f"expected 720 imagery-session trials, got {len(trials)}")
    exps = trials["run_label"].to_numpy(dtype=object)
    cues = trials["letter_cue"].to_numpy(dtype=object)
    cue_to_index = {
        stim.letter_cue.upper(): idx
        for idx, stim in enumerate(manifest.imagery_stimuli)
    }
    image_map: dict[str, int] = {}
    for cue, idx in cue_to_index.items():
        image_map[cue] = int(idx)
    return {"exps": exps, "cues": cues, "image_map": image_map}


def write_nsdimagery_stimuli_pkl3(
    out_path: Path,
    trials: pd.DataFrame,
    manifest: NsdImageryTestManifest,
) -> None:
    payload = build_imagery_stimulus_dict(trials, manifest)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.with_suffix(out_path.suffix + ".tmp")
    with tmp.open("wb") as handle:
        pickle.dump(payload, handle, protocol=3)
    tmp.replace(out_path)


def load_reference_trials_subject1(manifest: NsdImageryTestManifest) -> pd.DataFrame:
    design_dir = raw_nsd_imagery_dir() / "experiments" / "nsdimagery"
    cue_xlsx = design_dir / "cue_pair_list.xlsx"
    if not cue_xlsx.is_file():
        raise FileNotFoundError(f"missing NSD-Imagery cue file: {cue_xlsx}")
    return build_imagery_trials(1, design_dir, cue_xlsx, manifest)