"""Setting A/B train indices and imagery eval index tables (T-040)."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from typing import Any, Literal

import numpy as np
import pandas as pd

from mirage_ablation.config.paths import betas_masked_dir, raw_nsd_dir, splits_dir
from mirage_ablation.config.schema import NsdImageryTestManifest
from mirage_ablation.config.subjects import (
    SESSIONS,
    TEST_SUBJECTS,
    TRIALS_PER_SESSION,
    TUNE_SUBJECTS,
)
from mirage_ablation.ingest.preprocess import SettingBUnavailable, load_overlap_audit
from mirage_ablation.ingest.preprocess import (
    _audit_subject_keys,
    _setting_b_excluded_coco_ids,
)
from mirage_ablation.provenance import git_commit_short
from mirage_ablation.s0.training_mask import mirage_train_nsd_ids_for_subject

SettingKey = Literal["A", "B"]


class MissingTargetRowError(RuntimeError):
    """Perception train trial has no row in the Setting A target index."""


def _stim_csv_path(stim_csv: Path | None) -> Path:
    return stim_csv or raw_nsd_dir() / "experiments" / "nsd" / "nsd_stim_info_merged.csv"


def mirage_train_trial_count(
    stim_csv: Path,
    subject: int,
    n_sessions: int,
) -> int:
    """MIRAGE ``load_nsd`` training row count (R4: valid repeat scans, non-shared1000)."""
    stim = pd.read_csv(stim_csv)
    rep_columns = [f"subject{subject}_rep{j}" for j in range(3)]
    subj_col = f"subject{subject}"
    mask = (stim[subj_col] != 0) & (stim["shared1000"].astype(str).str.lower() != "true")
    subj_train = stim.loc[mask]
    scan_ids = subj_train[rep_columns].to_numpy(dtype=np.float64) - 1.0
    flat = scan_ids.reshape(-1)
    max_trials = n_sessions * TRIALS_PER_SESSION
    valid = (~np.isnan(flat)) & (flat >= 0) & (flat < max_trials)
    return int(valid.sum())


def mirage_train_nsd_ids_acquired(
    stim_csv: Path,
    subject: int,
    n_sessions: int,
) -> set[int]:
    """NSD IDs contributing to MIRAGE train rows after acquired-trial filter."""
    stim = pd.read_csv(stim_csv)
    rep_columns = [f"subject{subject}_rep{j}" for j in range(3)]
    subj_col = f"subject{subject}"
    mask = (stim[subj_col] != 0) & (stim["shared1000"].astype(str).str.lower() != "true")
    subj_train = stim.loc[mask]
    scan_ids = subj_train[rep_columns].to_numpy(dtype=np.float64) - 1.0
    nsd_ids = subj_train["nsdId"].to_numpy(dtype=np.int64)
    repeated_nsd = np.repeat(nsd_ids, 3)
    flat = scan_ids.reshape(-1)
    max_trials = n_sessions * TRIALS_PER_SESSION
    valid = (~np.isnan(flat)) & (flat >= 0) & (flat < max_trials)
    return set(int(x) for x in repeated_nsd[valid])


def _role_for_subject(subject: int) -> str:
    if subject in TEST_SUBJECTS:
        return "train"
    if subject in TUNE_SUBJECTS:
        return "tune"
    raise ValueError(f"unexpected subject_id {subject}")


def _target_row_map(target_index: pd.DataFrame) -> dict[int, int]:
    return {int(r["nsd_id"]): int(r["row"]) for _, r in target_index.iterrows()}


def _attach_target_rows(
    df: pd.DataFrame,
    target_index: pd.DataFrame,
) -> pd.DataFrame:
    tmap = _target_row_map(target_index)
    target_rows: list[int] = []
    for nsd_id in df["nsd_id"].astype(int):
        if nsd_id not in tmap:
            raise MissingTargetRowError(f"nsd_id {nsd_id} missing from target index")
        target_rows.append(tmap[nsd_id])
    out = df.copy()
    out["target_row"] = np.array(target_rows, dtype=np.int32)
    return out


def _train_frame_from_trials(
    trial_tables: dict[int, pd.DataFrame],
    *,
    setting: SettingKey,
    audit: dict[str, Any] | None = None,
) -> tuple[pd.DataFrame, dict[str, int], dict[str, dict[str, int]]]:
    """Build train/tune rows; return exclusions and per-subject counts."""
    audit = audit if audit is not None else load_overlap_audit()
    rows: list[pd.DataFrame] = []
    exclusion_totals: dict[str, int] = defaultdict(int)
    per_subject: dict[str, dict[str, int]] = {}

    for subject, trials in sorted(trial_tables.items()):
        subj_key = str(subject)
        n_shared = int(trials["shared1000"].astype(bool).sum())
        exclusion_totals["shared1000"] += n_shared
        base = trials[~trials["shared1000"].astype(bool)].copy()
        kept = base
        subj_excl = {"shared1000": n_shared}

        if setting == "B":
            if audit.get("clip_audit_status") != "complete":
                raise SettingBUnavailable(
                    f"clip_audit_status={audit.get('clip_audit_status')!r}; "
                    "Setting B requires complete CLIP overlap audit (B11)"
                )
            required = {str(s) for s in range(1, 9)}
            if _audit_subject_keys(audit) != required:
                missing = sorted(required - _audit_subject_keys(audit))
                raise SettingBUnavailable(
                    f"audit per_subject missing subjects {missing}; D8 requires all 8"
                )
            excluded = _setting_b_excluded_coco_ids(audit, subject)
            coco = kept["coco_image_id"].to_numpy(dtype=np.int64)
            drop_mask = np.isin(coco, list(excluded)) if excluded else np.zeros(len(kept), dtype=bool)
            if excluded and drop_mask.any():
                subj_audit = audit.get("per_subject", {}).get(subj_key, {})
                for reason, key in (
                    ("exact_seen", "exact_seen"),
                    ("semantic_neighbour", "semantic_neighbours"),
                    ("lemma_caption", "conceptual_lemma_caption_matches"),
                ):
                    cocos = {
                        int(e["coco_id"])
                        for e in (subj_audit.get(key) or [])
                        if isinstance(e, dict) and e.get("coco_id") is not None
                    }
                    n = int(np.isin(coco, list(cocos)).sum())
                    if n:
                        exclusion_totals[reason] += n
                        subj_excl[reason] = n
                extra_ids = subj_audit.get("setting_b_excluded_image_ids") or []
                extra = {int(c) for c in extra_ids}
                n_extra = int(np.isin(coco, list(extra)).sum()) if extra else 0
                if n_extra:
                    exclusion_totals["setting_b_image"] = exclusion_totals.get("setting_b_image", 0) + n_extra
                    subj_excl["setting_b_image"] = n_extra
            kept = kept.loc[~drop_mask].copy()

        if kept.empty and len(base) > 0 and setting == "B":
            pass
        kept["role"] = _role_for_subject(subject)
        rows.append(kept)
        per_subject[subj_key] = {
            "train_or_tune_rows": int(len(kept)),
            **subj_excl,
        }

    if not rows:
        raise ValueError("no train rows built")
    combined = pd.concat(rows, ignore_index=True)
    combined = combined.sort_values(["subject_id", "global_trial_index"]).reset_index(drop=True)
    return combined, dict(exclusion_totals), per_subject


def build_setting_a(
    trial_tables: dict[int, pd.DataFrame],
    target_index: pd.DataFrame,
) -> pd.DataFrame:
    frame, _, _ = _train_frame_from_trials(trial_tables, setting="A")
    out = frame[
        [
            "subject_id",
            "role",
            "global_trial_index",
            "session_id",
            "run_id",
            "trial_in_session",
            "nsd_id",
            "coco_image_id",
            "rep_index",
        ]
    ].copy()
    return _attach_target_rows(out, target_index)


def build_setting_b(
    trial_tables: dict[int, pd.DataFrame],
    target_index: pd.DataFrame,
    audit: dict[str, Any] | None = None,
) -> pd.DataFrame:
    frame, _, _ = _train_frame_from_trials(trial_tables, setting="B", audit=audit)
    out = frame[
        [
            "subject_id",
            "role",
            "global_trial_index",
            "session_id",
            "run_id",
            "trial_in_session",
            "nsd_id",
            "coco_image_id",
            "rep_index",
        ]
    ].copy()
    return _attach_target_rows(out, target_index)


def build_test_index(
    manifest: NsdImageryTestManifest,
    *,
    subjects: tuple[int, ...] = TEST_SUBJECTS,
) -> pd.DataFrame:
    return _build_imagery_eval_index(manifest, subjects)


def build_tune_imagery_index(
    manifest: NsdImageryTestManifest,
    *,
    subjects: tuple[int, ...] = TUNE_SUBJECTS,
) -> pd.DataFrame:
    return _build_imagery_eval_index(manifest, subjects)


def _build_imagery_eval_index(
    manifest: NsdImageryTestManifest,
    subjects: tuple[int, ...],
) -> pd.DataFrame:
    stimulus_order = [s.stimulus_id for s in manifest.imagery_stimuli]
    types = {s.stimulus_id: s.type for s in manifest.imagery_stimuli}
    rows: list[dict[str, object]] = []
    for subject in subjects:
        npz_path = betas_masked_dir(subject) / "imagery_mean16.npz"
        if not npz_path.is_file():
            raise FileNotFoundError(f"missing imagery_mean16 for subject {subject}: {npz_path}")
        with np.load(npz_path, allow_pickle=True) as data:
            file_sids = [str(x) for x in data["stimulus_ids"].tolist()]
        if file_sids != stimulus_order:
            raise ValueError(
                f"subj{subject:02d} imagery_mean16 stimulus order mismatch "
                f"(expected manifest order)"
            )
        for row_idx, sid in enumerate(stimulus_order):
            rows.append(
                {
                    "subject_id": np.int8(subject),
                    "stimulus_id": sid,
                    "type": types[sid],
                    "imagery_mean_row": np.int16(row_idx),
                }
            )
    df = pd.DataFrame(rows)
    return df.sort_values(["subject_id", "imagery_mean_row"]).reset_index(drop=True)


def verify_mirage_train_parity(
    train_indices: pd.DataFrame,
    stim_csv: Path | None = None,
    *,
    subjects: tuple[int, ...] = TEST_SUBJECTS,
) -> dict[str, Any]:
    """Cross-check test-subject train rows vs MIRAGE ``load_nsd`` (R4)."""
    stim_path = _stim_csv_path(stim_csv)
    results: dict[str, Any] = {}
    all_ok = True
    for subject in subjects:
        subj_rows = train_indices[train_indices["subject_id"].astype(int) == subject]
        n_sessions = SESSIONS[subject]
        expected_count = mirage_train_trial_count(stim_path, subject, n_sessions)
        actual_count = len(subj_rows)
        nsd_from_train = set(subj_rows["nsd_id"].astype(int))
        nsd_mirage = mirage_train_nsd_ids_acquired(stim_path, subject, n_sessions)
        nsd_mask_only = mirage_train_nsd_ids_for_subject(stim_path, subject)
        nsd_mask_acquired = nsd_mask_only & nsd_mirage
        count_ok = actual_count == expected_count
        set_ok = nsd_from_train == nsd_mask_acquired
        if not (count_ok and set_ok):
            all_ok = False
        results[str(subject)] = {
            "train_row_count": actual_count,
            "mirage_train_row_count": expected_count,
            "count_match": count_ok,
            "nsd_set_match": set_ok,
            "extra_nsd": sorted(nsd_from_train - nsd_mask_acquired),
            "missing_nsd": sorted(nsd_mask_acquired - nsd_from_train),
        }
    results["all_subjects_match"] = all_ok
    return results


def split_meta_payload(
    *,
    setting: SettingKey,
    manifest_sha256: str,
    audit_sha256: str,
    beta_version: str,
    train_indices: pd.DataFrame,
    trial_tables: dict[int, pd.DataFrame],
    audit: dict[str, Any] | None = None,
) -> dict[str, Any]:
    _, exclusion_totals, per_subject = _train_frame_from_trials(
        trial_tables, setting=setting, audit=audit if setting == "B" else None
    )
    no_target = 0
    exclusion_totals = dict(exclusion_totals)
    exclusion_totals["no_target"] = no_target
    return {
        "manifest_sha256": manifest_sha256,
        "audit_sha256": audit_sha256,
        "setting": setting,
        "beta_version": beta_version,
        "git_commit": git_commit_short() or "",
        "per_subject_counts": per_subject,
        "exclusion_counts": exclusion_totals,
        "train_rows": int(len(train_indices)),
        "test_index_rows": 72,
        "tune_imagery_rows": 72,
    }


def write_split_outputs(
    *,
    setting: SettingKey,
    manifest_sha_short: str,
    train_indices: pd.DataFrame,
    test_index: pd.DataFrame,
    tune_imagery_index: pd.DataFrame,
    split_meta: dict[str, Any],
    overwrite: bool,
) -> Path:
    out_dir = splits_dir(manifest_sha_short, setting)
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = {
        "train_indices": out_dir / "train_indices.parquet",
        "test_index": out_dir / "test_index.parquet",
        "tune_imagery_index": out_dir / "tune_imagery_index.parquet",
        "split_meta": out_dir / "split_meta.json",
    }
    if not overwrite:
        for p in paths.values():
            if p.is_file():
                raise FileExistsError(f"refusing to overwrite {p} (pass --overwrite)")

    train_indices.to_parquet(paths["train_indices"], index=False)
    test_index.to_parquet(paths["test_index"], index=False)
    tune_imagery_index.to_parquet(paths["tune_imagery_index"], index=False)
    paths["split_meta"].write_text(json.dumps(split_meta, indent=2) + "\n")
    return out_dir


def load_split_meta(setting: SettingKey, manifest_sha_short: str) -> dict[str, Any]:
    path = splits_dir(manifest_sha_short, setting) / "split_meta.json"
    return json.loads(path.read_text())