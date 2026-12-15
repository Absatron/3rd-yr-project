"""Track A TA.2 hard gate: L5 smoke evidence in registry (Abdullah 2026-12-14 policy)."""

from __future__ import annotations

import os
import subprocess
import sys
from typing import Any

import yaml

from mirage_ablation.config.paths import repo_root

_WAIVER_ENV = "ALLOW_TRACK_A_STALE_SMOKE"


def _load_registry() -> dict[str, Any]:
    reg_path = repo_root() / "runs" / "registry.yaml"
    if not reg_path.is_file():
        return {}
    try:
        return yaml.safe_load(reg_path.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError):
        return {}


def _gate_readiness_block(reg: dict[str, Any]) -> dict[str, Any]:
    return (reg.get("tracks") or {}).get("A", {}).get("gate_readiness") or {}


def current_git_head() -> str | None:
    try:
        out = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=repo_root(),
            check=True,
            capture_output=True,
            text=True,
        )
        return out.stdout.strip() or None
    except (OSError, subprocess.CalledProcessError):
        return None


def check_smoke_gate(*, waiver_note: str | None = None) -> tuple[list[str], list[str]]:
    """
    Validate registry smoke evidence before TA.2 gpuL submit.

    Returns (errors, warnings).
    """
    errors: list[str] = []
    warnings: list[str] = []

    reg = _load_registry()
    gate = _gate_readiness_block(reg)

    if not gate:
        errors.append("runs/registry.yaml missing tracks.A.gate_readiness")
        return errors, warnings

    smoke_pass = gate.get("smoke_pass")
    if smoke_pass is not True:
        errors.append(
            "gate_readiness.smoke_pass is not true — run track_a_smoke.sbatch to COMPLETED "
            "and set smoke_pass after verify-runtime PASS"
        )

    smoke_job_id = gate.get("smoke_job_id")
    if smoke_job_id is None or str(smoke_job_id).strip() == "":
        errors.append("gate_readiness.smoke_job_id missing — record Slurm smoke job id in registry")

    recorded_commit = gate.get("smoke_git_commit")
    head = current_git_head()
    if recorded_commit and head:
        rec = str(recorded_commit).strip()
        if not head.startswith(rec):
            if os.environ.get(_WAIVER_ENV, "").strip() in ("1", "true", "TRUE", "yes"):
                warnings.append(
                    f"smoke_git_commit {recorded_commit!r} != HEAD {head[:12]}… "
                    f"({_WAIVER_ENV}=1 waiver active)"
                )
            elif waiver_note:
                warnings.append(
                    f"smoke_git_commit {recorded_commit!r} != HEAD {head[:12]}… "
                    f"(investigator waiver: {waiver_note})"
                )
            else:
                errors.append(
                    f"smoke_git_commit {recorded_commit!r} does not match current HEAD {head} "
                    f"— re-run track_a_smoke.sbatch after git pull or set registry waiver note"
                )
    elif head and not recorded_commit:
        warnings.append("gate_readiness.smoke_git_commit unset — cannot verify smoke freshness")

    return errors, warnings


def require_smoke_gate() -> int:
    reg = _load_registry()
    gate = _gate_readiness_block(reg)
    waiver = gate.get("smoke_freshness_waiver")
    waiver_note = str(waiver).strip() if waiver else None
    if waiver_note and waiver_note.lower() in ("null", "none", "false"):
        waiver_note = None

    errors, warnings = check_smoke_gate(waiver_note=waiver_note)
    for msg in warnings:
        print(f"WARN: {msg}", file=sys.stderr)
    for msg in errors:
        print(f"FAIL: {msg}", file=sys.stderr)
    if errors:
        return 1
    print(
        "OK: smoke gate "
        f"(smoke_pass={gate.get('smoke_pass')}, smoke_job_id={gate.get('smoke_job_id')})"
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Track A L5 smoke registry gate (2026-12-14 policy)")
    parser.add_argument(
        "--require-smoke",
        action="store_true",
        help="Exit non-zero unless registry documents passing smoke with job id",
    )
    args = parser.parse_args(argv)
    if args.require_smoke:
        return require_smoke_gate()
    parser.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())