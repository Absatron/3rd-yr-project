"""nsdimagery_stimuli.pkl3 builder."""

import pandas as pd

from mirage_ablation.config.schema import ImageryStimulus, NsdImageryTestManifest
from mirage_ablation.track_a.stimulus_pkl3 import build_imagery_stimulus_dict


def _mini_manifest() -> NsdImageryTestManifest:
    stimuli: list[ImageryStimulus] = []
    cues = "ABCDEFGHIJKLMNOPQR"
    for i, kind in enumerate(["simple"] * 6 + ["complex"] * 6 + ["conceptual"] * 6):
        stimuli.append(
            ImageryStimulus(
                stimulus_id=f"{kind}_{i}",
                type=kind,  # type: ignore[arg-type]
                letter_cue=cues[i],
                coco_id=100 + i,
                nsd_id=i,
                target_label="t.png",
                overlap_label="x",
                strict_holdout=False,
            )
        )
    return NsdImageryTestManifest(
        version="1.0.0",
        created="2026-01-01T00:00:00Z",
        hash_algorithm="sha256",
        source_files=["a"],
        subjects=[1],
        tuning_subjects=[3],
        imagery_stimuli=stimuli,
    )


def test_build_imagery_stimulus_dict_requires_720_rows():
    manifest = _mini_manifest()
    trials = pd.DataFrame(
        {
            "run_label": ["visA"] * 60,
            "letter_cue": ["A"] * 60,
        }
    )
    try:
        build_imagery_stimulus_dict(trials, manifest)
    except ValueError as exc:
        assert "720" in str(exc)
    else:
        raise AssertionError("expected ValueError for wrong trial count")