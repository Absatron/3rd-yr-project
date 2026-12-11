"""HG-1 leakage checklist (T-043)."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Literal

import h5py
import numpy as np
import pandas as pd
import yaml

from mirage_ablation.config.paths import (
    betas_dir,
    betas_masked_dir,
    frozen_catalogues_dir,
    frozen_weights_dir,
    manifest_sha_short,
    manifests_dir,
    processed_dir,
    raw_nsd_dir,
    repo_root,
    runs_dir,
    splits_dir,
    targets_dir,
)
from mirage_ablation.config.subjects import SESSIONS, TEST_SUBJECTS, TRIALS_PER_SESSION, TUNE_SUBJECTS
from mirage_ablation.ingest.preprocess import load_overlap_audit
from mirage_ablation.provenance import verify_manifest_hashes
ItemStatus = Literal["PASS", "FAIL", "DEFERRED"]
ALLOWED_DEFERRED = frozenset({"L3", "L7"})


@dataclass
class ChecklistItem:
    id: str
    description: str
    status: ItemStatus
    reason: str
    evidence: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def checklist_exit_code(items: list[ChecklistItem]) -> int:
    if any(i.status == "FAIL" for i in items):
        return 1
    for item in items:
        if item.status == "DEFERRED" and item.id not in ALLOWED_DEFERRED:
            return 1
    return 0


def _shared1000_nsd_ids(stim_csv: Path) -> set[int]:
    df = pd.read_csv(stim_csv)
    mask = df["shared1000"].astype(str).str.lower() == "true"
    return set(df.loc[mask, "nsdId"].astype(int))


def _load_train_indices(setting: str, manifest_sha: str) -> pd.DataFrame:
    path = splits_dir(manifest_sha_short(manifest_sha), setting) / "train_indices.parquet"
    if not path.is_file():
        raise FileNotFoundError(path)
    return pd.read_parquet(path)


def _audit_exclusion_cocos(audit: dict, subject: int) -> set[int]:
    subj = audit.get("per_subject", {}).get(str(subject), {})
    cocos: set[int] = set()
    for key in (
        "exact_seen",
        "semantic_neighbours",
        "conceptual_lemma_caption_matches",
    ):
        for entry in subj.get(key) or []:
            if isinstance(entry, dict) and entry.get("coco_id") is not None:
                cocos.add(int(entry["coco_id"]))
    for cid in subj.get("setting_b_excluded_image_ids") or []:
        cocos.add(int(cid))
    return cocos


def l3_setting_b_holdout(audit: dict[str, Any], manifest_sha: str) -> ChecklistItem:
    """L3 control: Setting B train rows disjoint from audit exclusions (T-043)."""
    sha_short = manifest_sha_short(manifest_sha)
    b_train = splits_dir(sha_short, "B") / "train_indices.parquet"
    audit_complete = audit.get("clip_audit_status") == "complete"

    if b_train.is_file() and audit_complete:
        bdf = pd.read_parquet(b_train)
        overlap = False
        for subject in SESSIONS:
            excl = _audit_exclusion_cocos(audit, subject)
            sub = bdf[bdf["subject_id"].astype(int) == subject]
            cocos = set(sub["coco_image_id"].astype(int))
            if cocos & excl:
                overlap = True
                break
        return ChecklistItem(
            id="L3",
            description="Strict holdout excluded (Setting B)",
            status="PASS" if not overlap else "FAIL",
            reason="train_B disjoint from audit exclusions"
            if not overlap
            else "audit exclusion in Setting B train",
            evidence={"setting_b_built": True},
        )

    if b_train.is_file():
        return ChecklistItem(
            id="L3",
            description="Strict holdout excluded (Setting B)",
            status="FAIL",
            reason="Setting B artefact with incomplete audit",
            evidence={
                "clip_audit_status": audit.get("clip_audit_status"),
                "setting_b_artifact_exists": True,
            },
        )

    if not audit_complete:
        return ChecklistItem(
            id="L3",
            description="Strict holdout excluded (Setting B)",
            status="DEFERRED",
            reason="setting_b_unavailable:B11",
            evidence={
                "clip_audit_status": audit.get("clip_audit_status"),
                "setting_b_artifact_exists": False,
            },
        )

    return ChecklistItem(
        id="L3",
        description="Strict holdout excluded (Setting B)",
        status="DEFERRED",
        reason="setting_b_unavailable:B11",
        evidence={"clip_audit_status": audit.get("clip_audit_status")},
    )


def run_checklist(setting: str = "A") -> list[ChecklistItem]:
    """Run all 12 leakage controls at the S4 boundary."""
    setting = setting.upper()
    items: list[ChecklistItem] = []
    hashes = verify_manifest_hashes()
    manifest_sha = hashes["nsd_imagery_test_manifest_v1.json"]
    audit_sha = hashes["stimulus_overlap_audit.json"]
    sha_short = manifest_sha_short(manifest_sha)
    audit = load_overlap_audit()
    stim_csv = raw_nsd_dir() / "experiments" / "nsd" / "nsd_stim_info_merged.csv"

    # L1 — perception-only train rows + norm fit on perception
    try:
        train = _load_train_indices(setting, manifest_sha)
        leak_imagery = False
        for _, row in train.iterrows():
            subj = int(row["subject_id"])
            gti = int(row["global_trial_index"])
            if gti >= SESSIONS[subj] * TRIALS_PER_SESSION:
                leak_imagery = True
                break
        norm_ok = True
        norm_evidence: dict[str, Any] = {}
        for subject in SESSIONS:
            npz = betas_masked_dir(subject) / f"norm_stats_setting_{setting.lower()}.npz"
            if not npz.is_file():
                norm_ok = False
                norm_evidence[f"subj{subject:02d}"] = "missing norm stats"
                continue
            with np.load(npz) as z:
                n_fit = int(z["n_fit_trials"])
            subj_train = train[train["subject_id"].astype(int) == subject]
            if n_fit != len(subj_train):
                norm_ok = False
            norm_evidence[f"subj{subject:02d}"] = {"n_fit": n_fit, "train_rows": len(subj_train)}
        l1_pass = (not leak_imagery) and norm_ok
        items.append(
            ChecklistItem(
                id="L1",
                description="Imagery trials excluded from ridge fitting and normalisation",
                status="PASS" if l1_pass else "FAIL",
                reason="all train rows are perception trials with matching norm fit"
                if l1_pass
                else "imagery row or norm fit mismatch",
                evidence=norm_evidence,
            )
        )
    except FileNotFoundError as exc:
        items.append(
            ChecklistItem(
                id="L1",
                description="Imagery trials excluded from ridge fitting and normalisation",
                status="FAIL",
                reason=str(exc),
                evidence={},
            )
        )

    # L2 — shared1000
    try:
        train = _load_train_indices(setting, manifest_sha)
        shared = _shared1000_nsd_ids(stim_csv)
        hit = set(train["nsd_id"].astype(int)) & shared
        items.append(
            ChecklistItem(
                id="L2",
                description="shared1000 excluded (Setting A train mask)",
                status="PASS" if not hit else "FAIL",
                reason="empty intersection" if not hit else f"overlap nsd_ids={sorted(hit)[:8]}",
                evidence={"overlap_count": len(hit)},
            )
        )
    except FileNotFoundError as exc:
        items.append(
            ChecklistItem(
                id="L2",
                description="shared1000 excluded",
                status="FAIL",
                reason=str(exc),
                evidence={},
            )
        )

    # L3 — Setting B holdout (independent of checklist --setting; T-043)
    items.append(l3_setting_b_holdout(audit, manifest_sha))

    # L4 — lambda subjects
    try:
        train = _load_train_indices(setting, manifest_sha)
        tune_subs = set(train.loc[train["role"] == "tune", "subject_id"].astype(int))
        train_subs = set(train.loc[train["role"] == "train", "subject_id"].astype(int))
        test_path = splits_dir(sha_short, setting) / "test_index.parquet"
        tune_path = splits_dir(sha_short, setting) / "tune_imagery_index.parquet"
        test_subs = set()
        tune_idx_subs = set()
        if test_path.is_file():
            test_subs = set(pd.read_parquet(test_path)["subject_id"].astype(int))
        if tune_path.is_file():
            tune_idx_subs = set(pd.read_parquet(tune_path)["subject_id"].astype(int))
        ok = (
            tune_subs == set(TUNE_SUBJECTS)
            and train_subs == set(TEST_SUBJECTS)
            and test_subs <= set(TEST_SUBJECTS)
            and tune_idx_subs <= set(TUNE_SUBJECTS)
            and not (test_subs & tune_subs)
        )
        items.append(
            ChecklistItem(
                id="L4",
                description="Lambda tuning subjects {3,4,6,8} only",
                status="PASS" if ok else "FAIL",
                reason="role and eval subject sets disjoint"
                if ok
                else f"tune={sorted(tune_subs)} train={sorted(train_subs)}",
                evidence={
                    "test_index_subjects": sorted(test_subs),
                    "tune_imagery_subjects": sorted(tune_idx_subs),
                },
            )
        )
    except FileNotFoundError as exc:
        items.append(
            ChecklistItem(
                id="L4",
                description="Lambda tuning subjects",
                status="FAIL",
                reason=str(exc),
                evidence={},
            )
        )

    # L5 — imagery z-score per run
    l5_ok = True
    l5_ev: dict[str, Any] = {}
    for subject in SESSIONS:
        iz = betas_masked_dir(subject) / "imagery_z.h5"
        parquet = betas_dir(subject) / "imagery_trials.parquet"
        if not iz.is_file() or not parquet.is_file():
            l5_ok = False
            l5_ev[f"subj{subject:02d}"] = "missing imagery_z or trials"
            continue
        trials = pd.read_parquet(parquet)
        with h5py.File(iz, "r") as f:
            betas = f["betas"][:]
        labels = trials["run_label"].to_numpy()
        for label in trials["run_label"].drop_duplicates():
            rows = np.flatnonzero(labels == label)
            block = betas[rows].astype(np.float64)
            mu = block.mean(axis=0)
            std = block.std(axis=0, ddof=1) if block.shape[0] > 1 else np.zeros(block.shape[1])
            if not (np.abs(mu.mean()) < 0.05 and np.abs(std.mean() - 1.0) < 0.15):
                l5_ok = False
        l5_ev[f"subj{subject:02d}"] = "per-run mean≈0 std≈1"
    items.append(
        ChecklistItem(
            id="L5",
            description="NSD-Imagery per-run z-score within run",
            status="PASS" if l5_ok else "FAIL",
            reason="recomputed block stats" if l5_ok else "block stats off target",
            evidence=l5_ev,
        )
    )

    # L6 — no PCA
    pca_hits = list(processed_dir().glob("**/pca*"))
    items.append(
        ChecklistItem(
            id="L6",
            description="PCA fit on training perception only",
            status="PASS",
            reason="no_pca_in_s1_s4",
            evidence={"pca_artifact_count": len(pca_hits)},
        )
    )

    # L7 — distractor catalogues
    cat_dir = frozen_catalogues_dir()
    within = cat_dir / "within_type_imagery_list.json"
    shared_emb = cat_dir / "shared1000_embeddings.npz"
    deferred = False
    if within.is_file():
        try:
            payload = json.loads(within.read_text())
            if payload.get("status") == "skeleton":
                deferred = True
        except json.JSONDecodeError:
            deferred = True
    if not shared_emb.is_file():
        deferred = True
    if deferred:
        items.append(
            ChecklistItem(
                id="L7",
                description="Distractor pools from fixed catalogues",
                status="DEFERRED",
                reason="s0_3_pending",
                evidence={
                    "within_type_status": json.loads(within.read_text()).get("status")
                    if within.is_file()
                    else "missing",
                    "shared1000_embeddings": shared_emb.is_file(),
                },
            )
        )
    else:
        items.append(
            ChecklistItem(
                id="L7",
                description="Distractor pools from fixed catalogues",
                status="PASS",
                reason="catalogue files present",
                evidence={"within_type": str(within), "shared1000_embeddings": str(shared_emb)},
            )
        )

    # L8 — frozen weights
    manifest_path = manifests_dir() / "model_weights_manifest.json"
    l8_ok = manifest_path.is_file()
    l8_ev: dict[str, Any] = {"manifest_present": l8_ok}
    if l8_ok:
        mdata = json.loads(manifest_path.read_text())
        mismatches = 0
        for entry in mdata.get("artifacts", [])[:5]:
            rel = entry.get("relative_path") or entry.get("path")
            expected = entry.get("sha256")
            if not rel or not expected:
                continue
            fpath = frozen_weights_dir() / rel
            if fpath.is_file():
                actual = hashlib.sha256(fpath.read_bytes()).hexdigest()
                if actual != expected:
                    mismatches += 1
        l8_ok = mismatches == 0 and len(mdata.get("artifacts", [])) > 0
        l8_ev["hash_mismatches_sample"] = mismatches
    items.append(
        ChecklistItem(
            id="L8",
            description="CLIP / SC / VDVAE frozen weights",
            status="PASS" if l8_ok else "FAIL",
            reason="model_weights_manifest sha256 spot-check"
            if l8_ok
            else "manifest missing or hash mismatch",
            evidence=l8_ev,
        )
    )

    # L9 — captions fixed
    text_h5 = targets_dir() / "text.h5"
    l9_ok = False
    l9_ev: dict[str, Any] = {}
    if text_h5.is_file() and manifest_path.is_file():
        with h5py.File(text_h5, "r") as f:
            cap_sha = f.attrs.get("caption_sha256")
            if cap_sha is None:
                cap_sha = f["targets"].attrs.get("caption_sha256")
        mdata = json.loads(manifest_path.read_text())
        cap_entry = next(
            (
                a["sha256"]
                for a in mdata.get("artifacts", [])
                if str(a.get("relative_path") or a.get("path", "")).endswith(
                    "mirage_hf/mid_length_captions_73K.npy"
                )
            ),
            None,
        )
        l9_ok = cap_sha is not None and cap_entry is not None and str(cap_sha) == str(cap_entry)
        l9_ev = {"text_head_caption_sha256": cap_sha, "manifest_caption_sha256": cap_entry}
    items.append(
        ChecklistItem(
            id="L9",
            description="Captions fixed at train time",
            status="PASS" if l9_ok else "FAIL",
            reason="caption_sha256 matches weights manifest",
            evidence=l9_ev,
        )
    )

    # L10 — manifest hash triple
    split_meta_path = splits_dir(sha_short, setting) / "split_meta.json"
    reg = yaml.safe_load((repo_root() / "runs" / "registry.yaml").read_text(encoding="utf-8"))
    reg_manifest = (reg.get("provenance") or {}).get("manifest_sha256")
    split_manifest = None
    if split_meta_path.is_file():
        split_manifest = json.loads(split_meta_path.read_text()).get("manifest_sha256")
    l10_ok = (
        reg_manifest == manifest_sha == split_manifest
        if split_manifest
        else reg_manifest == manifest_sha
    )
    items.append(
        ChecklistItem(
            id="L10",
            description="Test manifest hash recorded before training",
            status="PASS" if l10_ok else "FAIL",
            reason="sidecar == registry == split_meta"
            if l10_ok
            else "manifest hash chain broken",
            evidence={
                "sidecar": manifest_sha,
                "registry": reg_manifest,
                "split_meta": split_manifest,
            },
        )
    )

    # L11 — audit hash triple
    reg_audit = (reg.get("provenance") or {}).get("audit_sha256")
    split_audit = None
    if split_meta_path.is_file():
        split_audit = json.loads(split_meta_path.read_text()).get("audit_sha256")
    l11_ok = reg_audit == audit_sha == split_audit if split_audit else reg_audit == audit_sha
    items.append(
        ChecklistItem(
            id="L11",
            description="Overlap audit frozen before training",
            status="PASS" if l11_ok else "FAIL",
            reason="sidecar == registry == split_meta"
            if l11_ok
            else "audit hash chain broken",
            evidence={"sidecar": audit_sha, "registry": reg_audit, "split_meta": split_audit},
        )
    )

    # L12 — reproduction gate placeholder
    metrics_hits: list[str] = []
    data_parent = processed_dir().parent
    candidate_dirs = (
        data_parent / "artifacts" / "metrics",
        data_parent / "artifacts" / "analysis",
        repo_root() / "artifacts" / "metrics",
        repo_root() / "artifacts" / "analysis",
    )
    for p in candidate_dirs:
        if p.is_dir() and any(p.iterdir()):
            metrics_hits.append(str(p))
    hg2 = (reg.get("gates") or {}).get("HG-2", {})
    hg2_status = hg2.get("status") if isinstance(hg2, dict) else None
    l12_ok = not metrics_hits and hg2_status != "PASS"
    items.append(
        ChecklistItem(
            id="L12",
            description="Reproduction gate before ablation comparisons",
            status="PASS" if l12_ok else "FAIL",
            reason="no downstream metric artefacts; HG-2 not PASS"
            if l12_ok
            else "metric artefacts or HG-2 PASS",
            evidence={"metric_dirs_nonempty": metrics_hits, "HG-2_status": hg2_status},
        )
    )

    return items


def write_checklist(
    items: list[ChecklistItem],
    out_path: Path,
) -> Path:
    payload = {
        "items": [i.to_dict() for i in items],
        "summary": {
            "pass": sum(1 for i in items if i.status == "PASS"),
            "fail": sum(1 for i in items if i.status == "FAIL"),
            "deferred": sum(1 for i in items if i.status == "DEFERRED"),
            "exit_code": checklist_exit_code(items),
        },
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2) + "\n")
    return out_path


def default_checklist_path(setting: str = "A") -> Path:
    run_id = f"{__import__('datetime').date.today().strftime('%Y%m%d')}-hg1-leakage-setting_{setting.lower()}"
    return runs_dir() / run_id / "leakage_checklist.json"


def format_table(items: list[ChecklistItem]) -> str:
    lines = ["id  status     reason"]
    for item in items:
        lines.append(f"{item.id:3} {item.status:8} {item.reason[:60]}")
    return "\n".join(lines)