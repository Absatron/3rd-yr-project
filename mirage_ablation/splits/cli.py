"""S4 splits CLI (T-041)."""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import h5py
from mirage_ablation.config.paths import (
    betas_dir,
    betas_masked_dir,
    manifest_sha_short,
    manifests_dir,
    splits_dir,
    targets_dir,
)
from mirage_ablation.config.schema import NsdImageryTestManifest
from mirage_ablation.config.subjects import SESSIONS
from mirage_ablation.ingest.preprocess import SettingBUnavailable, load_overlap_audit
from mirage_ablation.provenance import (
    ManifestHashError,
    git_commit_short,
    make_run_id,
    new_run_record,
    verify_manifest_hashes,
    write_run_record,
)
from mirage_ablation.splits.build_indices import (
    build_setting_a,
    build_setting_b,
    build_test_index,
    build_tune_imagery_index,
    split_meta_payload,
    verify_mirage_train_parity,
    write_split_outputs,
)
from mirage_ablation.targets.index import build_target_index, load_trial_tables_from_s1


class UpstreamProvenanceError(RuntimeError):
    """S1/S2/S3 attrs disagree on beta_version or git_commit."""


def _expected_beta_version() -> str:
    env = os.environ.get("BETA_VERSION")
    if env:
        return env
    import yaml

    from mirage_ablation.config.paths import repo_root

    reg = yaml.safe_load((repo_root() / "runs" / "registry.yaml").read_text(encoding="utf-8"))
    decisions = reg.get("implementation_decisions", {})
    beta = decisions.get("D1_beta_version")
    if not beta:
        raise UpstreamProvenanceError("D1_beta_version not found in registry and BETA_VERSION unset")
    return str(beta)


def _read_h5_beta_version(path: Path) -> str:
    with h5py.File(path, "r") as f:
        return str(f["betas"].attrs.get("beta_version", ""))


def _read_h5_git_commit(path: Path) -> str:
    with h5py.File(path, "r") as f:
        return str(f["betas"].attrs.get("git_commit", ""))


def verify_upstream_stages(expected_beta: str) -> list[str]:
    """Require consistent beta_version across S1–S3; warn on mixed git_commit attrs."""
    warnings: list[str] = []
    git_seen: set[str] = set()
    for subject in SESSIONS:
        s1 = betas_dir(subject) / "perception.h5"
        if not s1.is_file():
            raise FileNotFoundError(f"missing S1 artifact {s1}")
        bv = _read_h5_beta_version(s1)
        if bv != expected_beta:
            raise UpstreamProvenanceError(
                f"subj{subject:02d} perception.h5 beta_version={bv!r} != {expected_beta!r}"
            )
        gc = _read_h5_git_commit(s1)
        if gc:
            git_seen.add(gc)

        s2 = betas_masked_dir(subject) / "perception_z_setting_a.h5"
        if not s2.is_file():
            raise FileNotFoundError(f"missing S2 artifact {s2}")
        bv2 = _read_h5_beta_version(s2)
        if bv2 != expected_beta:
            raise UpstreamProvenanceError(
                f"subj{subject:02d} perception_z_setting_a beta_version={bv2!r}"
            )
        gc2 = _read_h5_git_commit(s2)
        if gc2:
            git_seen.add(gc2)

    meta_path = targets_dir() / "targets_meta.json"
    if not meta_path.is_file():
        raise FileNotFoundError(f"missing S3 targets_meta.json: {meta_path}")
    meta = json.loads(meta_path.read_text())
    meta_beta = meta.get("beta_version")
    if meta_beta and meta_beta != expected_beta:
        raise UpstreamProvenanceError(
            f"targets_meta beta_version={meta_beta!r} != {expected_beta!r}"
        )
    meta_git = meta.get("git_commit")
    if meta_git:
        git_seen.add(str(meta_git))

    if len(git_seen) > 1:
        warnings.append(
            "mixed git_commit attrs across S1/S2/S3 "
            f"({sorted(git_seen)}); split_meta records current HEAD"
        )
    return warnings


def _load_manifest(path: str | None) -> NsdImageryTestManifest:
    mp = Path(path) if path else manifests_dir() / "nsd_imagery_test_manifest_v1.json"
    return NsdImageryTestManifest.model_validate_json(mp.read_text(encoding="utf-8"))


def run_s4(args: argparse.Namespace) -> int:
    setting = args.setting.upper()
    if setting not in ("A", "B"):
        print(f"invalid --setting {args.setting}", file=sys.stderr)
        return 2

    try:
        manifest_hashes = verify_manifest_hashes()
    except ManifestHashError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    expected_beta = _expected_beta_version()
    try:
        upstream_warnings = verify_upstream_stages(expected_beta)
    except (UpstreamProvenanceError, FileNotFoundError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    for warn in upstream_warnings:
        print(f"WARNING: {warn}", file=sys.stderr)

    manifest = _load_manifest(args.manifest)
    audit = load_overlap_audit()
    trial_tables = load_trial_tables_from_s1()
    target_index = build_target_index(trial_tables, manifest, audit)

    manifest_sha = manifest_hashes["nsd_imagery_test_manifest_v1.json"]
    audit_sha = manifest_hashes["stimulus_overlap_audit.json"]
    sha_short = manifest_sha_short(manifest_sha)

    out_dir = splits_dir(sha_short, setting)
    if not args.overwrite and (out_dir / "train_indices.parquet").is_file():
        print(f"outputs exist under {out_dir}; use --overwrite", file=sys.stderr)
        return 1

    started = datetime.now(timezone.utc)
    run_id = make_run_id("S4", setting)

    try:
        if setting == "A":
            train_indices = build_setting_a(trial_tables, target_index)
        else:
            train_indices = build_setting_b(trial_tables, target_index, audit)
    except SettingBUnavailable as exc:
        print(f"SettingBUnavailable: {exc}", file=sys.stderr)
        return 2

    if setting == "A":
        parity = verify_mirage_train_parity(train_indices)
        if not parity.get("all_subjects_match"):
            print(f"MIRAGE parity failed: {parity}", file=sys.stderr)
            return 1
    else:
        parity = {
            "all_subjects_match": None,
            "skipped": True,
            "reason": "R4 MIRAGE load_nsd parity applies to Setting A test subjects only (T-040)",
        }

    test_index = build_test_index(manifest)
    tune_index = build_tune_imagery_index(manifest)
    if len(test_index) != 72 or len(tune_index) != 72:
        print("test/tune imagery index row count != 72", file=sys.stderr)
        return 1

    meta = split_meta_payload(
        setting=setting,  # type: ignore[arg-type]
        manifest_sha256=manifest_sha,
        audit_sha256=audit_sha,
        beta_version=expected_beta,
        train_indices=train_indices,
        trial_tables=trial_tables,
        audit=audit if setting == "B" else None,
    )
    meta["mirage_parity"] = parity

    out_path = write_split_outputs(
        setting=setting,  # type: ignore[arg-type]
        manifest_sha_short=sha_short,
        train_indices=train_indices,
        test_index=test_index,
        tune_imagery_index=tune_index,
        split_meta=meta,
        overwrite=args.overwrite,
    )

    record = new_run_record(
        run_id=run_id,
        stage_id="S4",
        setting=f"setting_{setting.lower()}",
        beta_version=expected_beta,
        manifest_hashes=manifest_hashes,
    )
    record.finished_at = datetime.now(timezone.utc).isoformat()
    record.exit_code = 0
    record.output_paths = [
        str(out_path / "train_indices.parquet"),
        str(out_path / "test_index.parquet"),
        str(out_path / "tune_imagery_index.parquet"),
        str(out_path / "split_meta.json"),
    ]
    write_run_record(
        record,
        stage_meta={
            "argv": sys.argv,
            "setting": setting,
            "mirage_parity": parity,
            "upstream_warnings": upstream_warnings,
            "duration_seconds": (datetime.now(timezone.utc) - started).total_seconds(),
        },
    )
    print(f"S4 PASS setting {setting} → {out_path}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Track B S4 train/eval splits")
    parser.add_argument("--setting", choices=["A", "a", "B", "b"], required=True)
    parser.add_argument("--manifest", type=str, default=None)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)
    return run_s4(args)


if __name__ == "__main__":
    raise SystemExit(main())