"""Train-only target image index with D4 audited exceptions (T-033)."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from mirage_ablation.config.paths import betas_dir, manifests_dir, targets_dir
from mirage_ablation.config.schema import NsdImageryTestManifest
from mirage_ablation.config.subjects import SESSIONS
from mirage_ablation.s0.training_mask import TEST_SUBJECTS


class ImageryLeakError(RuntimeError):
    """Unaudited imagery stimulus present in Setting A target index."""


def load_trial_tables_from_s1() -> dict[int, pd.DataFrame]:
    tables: dict[int, pd.DataFrame] = {}
    for subject in SESSIONS:
        parquet = betas_dir(subject) / "perception_trials.parquet"
        if not parquet.is_file():
            raise FileNotFoundError(f"missing S1 trial table {parquet}")
        tables[subject] = pd.read_parquet(parquet)
    return tables


def _imagery_maps(
    manifest: NsdImageryTestManifest,
) -> tuple[dict[int, str], dict[int, str]]:
    by_nsd: dict[int, str] = {}
    by_coco: dict[int, str] = {}
    for stim in manifest.imagery_stimuli:
        if stim.nsd_id is not None:
            by_nsd[int(stim.nsd_id)] = stim.stimulus_id
        if stim.coco_id is not None:
            by_coco[int(stim.coco_id)] = stim.stimulus_id
    return by_nsd, by_coco


def build_target_index(
    trial_tables: dict[int, pd.DataFrame],
    manifest: NsdImageryTestManifest,
    audit: dict[str, Any],
) -> pd.DataFrame:
    by_nsd_img, by_coco_img = _imagery_maps(manifest)
    agg: dict[int, dict[str, Any]] = {}
    seen: defaultdict[int, set[int]] = defaultdict(set)

    for subject, df in trial_tables.items():
        sub = df[~df["shared1000"].astype(bool)]
        for _, row in sub.iterrows():
            nsd_id = int(row["nsd_id"])
            coco_id = int(row["coco_image_id"])
            seen[nsd_id].add(int(subject))
            if nsd_id not in agg:
                stim_id: str | None = by_nsd_img.get(nsd_id) or by_coco_img.get(coco_id)
                agg[nsd_id] = {
                    "nsd_id": np.int32(nsd_id),
                    "coco_image_id": np.int64(coco_id),
                    "imagery_overlap": stim_id is not None,
                    "imagery_stimulus_id": stim_id,
                }

    rows = sorted(agg.values(), key=lambda r: int(r["nsd_id"]))
    for i, rec in enumerate(rows):
        nsd_id = int(rec["nsd_id"])
        subs = sorted(seen[nsd_id])
        rec["row"] = np.int32(i)
        rec["seen_by_subjects"] = [np.int8(s) for s in subs]
        rec["in_setting_a_train"] = True

    index = pd.DataFrame(rows)
    check_no_imagery_leak(index, audit)
    return index


def check_no_imagery_leak(
    index: pd.DataFrame,
    audit: dict[str, Any],
) -> list[dict[str, Any]]:
    """
    Test-subject overlaps must appear in ``stimulus_overlap_audit`` exact_seen.
    Tuning-subject-only overlaps are reported, not errors.
    """
    per_subject = audit.get("per_subject") or {}
    exceptions: list[dict[str, Any]] = []
    test_set = set(TEST_SUBJECTS)

    for _, row in index[index["imagery_overlap"].astype(bool)].iterrows():
        nsd_id = int(row["nsd_id"])
        coco_id = int(row["coco_image_id"])
        stim_id = row.get("imagery_stimulus_id")
        seen = [int(s) for s in row["seen_by_subjects"]]
        test_seen = [s for s in seen if s in test_set]
        tune_seen = [s for s in seen if s not in test_set]

        for subj in test_seen:
            entry = per_subject.get(str(subj), {})
            exact = entry.get("exact_seen") or []
            audited_cocos = {int(e["coco_id"]) for e in exact if "coco_id" in e}
            if coco_id not in audited_cocos:
                raise ImageryLeakError(
                    f"nsd_id={nsd_id} coco_id={coco_id} imagery overlap for test "
                    f"subject {subj} not in audit exact_seen"
                )
            exceptions.append(
                {
                    "nsd_id": nsd_id,
                    "coco_image_id": coco_id,
                    "imagery_stimulus_id": stim_id,
                    "subject_id": subj,
                    "audited": True,
                }
            )

        for subj in tune_seen:
            if test_seen:
                continue
            exceptions.append(
                {
                    "nsd_id": nsd_id,
                    "coco_image_id": coco_id,
                    "imagery_stimulus_id": stim_id,
                    "subject_id": subj,
                    "audited": "tuning_only",
                }
            )

    return exceptions


def assert_no_shared1000_ids(index: pd.DataFrame, stim_csv: Path) -> None:
    """Unit-test helper: shared1000 CSV rows never enter the index."""
    stim = pd.read_csv(stim_csv)
    shared = set(stim.loc[stim["shared1000"].astype(str).str.lower() == "true", "nsdId"].astype(int))
    hit = set(index["nsd_id"].astype(int)) & shared
    if hit:
        raise ImageryLeakError(f"shared1000 nsd_ids in target index: {sorted(hit)[:5]}...")


def write_target_index(index: pd.DataFrame, path: Path | None = None) -> Path:
    out = path or (targets_dir() / "index.parquet")
    out.parent.mkdir(parents=True, exist_ok=True)
    index.to_parquet(out, index=False)
    return out


def load_overlap_audit() -> dict[str, Any]:
    path = manifests_dir() / "stimulus_overlap_audit.json"
    return json.loads(path.read_text())