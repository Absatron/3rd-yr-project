"""Track A mirage_dataset path preflight (TA.2–TA.5)."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from mirage_ablation.track_a.materialise import TRACK_A_CACHE_WEIGHT_FILES
from mirage_ablation.track_a.paths import TrackAPaths


@dataclass
class PreflightCheck:
    path: str
    required: bool
    present: bool
    note: str = ""


@dataclass
class PreflightResult:
    checks: list[PreflightCheck] = field(default_factory=list)
    blockers: list[str] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return not self.blockers


def _check(path: Path, *, required: bool = True, note: str = "") -> PreflightCheck:
    present = path.is_file() or path.is_dir()
    return PreflightCheck(
        path=str(path),
        required=required,
        present=present,
        note=note,
    )


def run_preflight(paths: TrackAPaths) -> PreflightResult:
    result = PreflightResult()
    root = paths.mirage_notebook_data_path

    required_files: list[tuple[Path, str]] = [
        (root / "coco_images_224_float16.hdf5", "MIRAGE Train / eval image store"),
        (
            root / "nsddata" / "experiments" / "nsd" / "nsd_stim_info_merged.csv",
            "load_nsd stimulus table",
        ),
        (
            root / "preprocessed_data" / "mid_length_captions_73K.npy",
            "default medium captions",
        ),
        (
            root / "nsddata_stimuli" / "stimuli" / "nsdimagery_stimuli.pkl3",
            "load_nsd_mental_imagery metadata",
        ),
        (
            root / "nsddata_stimuli" / "stimuli" / "imagery_stimuli_18.pt",
            "eval imagery reference images",
        ),
    ]

    for subj in paths.gate_subjects:
        required_files.append(
            (
                root / f"betas_all_subj{subj:02d}_fp32_renorm.hdf5",
                f"perception betas subject {subj}",
            )
        )
        required_files.append(
            (
                root / "preprocessed_data" / f"subject{subj}" / "nsd_imagery.pt",
                f"imagery betas subject {subj}",
            )
        )

    for path, note in required_files:
        check = _check(path, required=("optional" not in note), note=note)
        result.checks.append(check)
        if check.required and not check.present:
            result.blockers.append(f"missing: {path} ({note})")

    cache_dir = paths.scratch_root / "cache" / "track_a"
    for name in TRACK_A_CACHE_WEIGHT_FILES:
        weight_path = cache_dir / name
        note = f"MIRAGE Train cache_dir embedder/VDVAE ({name})"
        check = _check(weight_path, note=note)
        result.checks.append(check)
        if not check.present:
            result.blockers.append(
                f"missing: {weight_path} ({note}) — run materialise or symlink from "
                "frozen_weights/mirage_hf/"
            )

    gate_metrics = (
        paths.reproduction_gate_root
        / "metrics"
        / "reconstruction_table.csv"
    )
    metrics_check = _check(
        gate_metrics,
        required=False,
        note="TA.4 output (optional until eval completes)",
    )
    result.checks.append(metrics_check)

    return result


def format_preflight_table(result: PreflightResult) -> str:
    lines = ["Track A mirage_dataset preflight", "-" * 72]
    for check in result.checks:
        flag = "PASS" if check.present else ("FAIL" if check.required else "SKIP")
        lines.append(f"{flag:4} {check.path}")
        if check.note:
            lines.append(f"     ({check.note})")
    if result.blockers:
        lines.append("BLOCKERS:")
        for blocker in result.blockers:
            lines.append(f"  - {blocker}")
    else:
        lines.append("OVERALL: PASS")
    return "\n".join(lines)