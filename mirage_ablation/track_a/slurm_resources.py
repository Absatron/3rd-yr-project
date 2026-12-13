"""Track A Slurm resource policy (B16 train OOM — jobs 26419488, 26419888)."""

from __future__ import annotations

import os
import re
import sys
from typing import Any

import yaml

from mirage_ablation.config.paths import repo_root

# Execution plan § CSF3: MIRAGE paper cites ~512 GB host RAM; CSF gpuL caps host RAM at ~125 GB/GPU
# (docs/CSF/nvidia_gpu_jobs.md; sbatch rejects >128760 MiB on 1×gpuL — verified 2026-12-13).
# Pilot 26419488 OOM @ default ~10.7G; 26419888 OOM @ --mem=120G, MaxRSS ~110GB (cell 9/17 ridge).
MIN_TRAIN_MEM_MIB = 100_000  # ~98 GiB — fail below this (default gpuL ~10G is insufficient)
CSF_GPU_MAX_MEM_PER_GPU_MIB = 125 * 1024  # 128000 — documented ~125G per GPU
CSF_SLURM_MAX_MEM_1GPU_MIB = 128_760  # Slurm allocation cap (1× gpuL), 2026-12-13 sbatch error
CSF_SLURM_MAX_MEM_2GPU_MIB = 257_520  # 2× gpuL proportional cap
MIRAGE_PAPER_RAM_GIB = 512
# Documented ridge host RAM exceeds single-GPU CSF cap; pilot 26419888 OOM at 120G request.
DOCUMENTED_RIDGE_EXCEEDS_1GPU_CAP_MIB = 121 * 1024
RECOMMENDED_TRAIN_MEM = "120G"  # superseded for production — see TRAIN_RESOURCE_TIERS
PRIMARY_TRAIN_PARTITION = "gpuL"
_GPU_HIGHMEM_PARTITIONS = frozenset({"gpuH", "gpuH_short", "gpuHNVL", "gpuA", "gpuA40GB"})
_TRAIN_ALLOWED_PARTITIONS = frozenset({PRIMARY_TRAIN_PARTITION}) | _GPU_HIGHMEM_PARTITIONS
_CSF_PER_GPU_CAP_PARTITIONS = frozenset({PRIMARY_TRAIN_PARTITION, "gpuA", "gpuA40GB"})

# Approved tiers (B16.2 CSF sbatch --test-only 2026-12-13). Keys match registry gate_readiness.train_resource_tier.
TRAIN_RESOURCE_TIERS: dict[str, dict[str, Any]] = {
    "gpuL_2gpu_240G": {
        "partition": "gpuL",
        "min_gpus": 2,
        "min_mem_mib": 240 * 1024,
        "note": "2× L40S unlocks ~250G Slurm host RAM on same 512G node (MIRAGE may use 1 GPU).",
    },
    "gpuL_4gpu_500G": {
        "partition": "gpuL",
        "min_gpus": 4,
        "min_mem_mib": 500 * 1024,
        "note": "Near MIRAGE paper 512G within CSF 4×125G/GPU Slurm cap; uses f@pou 4-GPU quota.",
    },
}

_SLURM_MEM_RE = re.compile(r"^(\d+)([MmGgTt]?)$")


def parse_slurm_mem_mib(value: str | None) -> int | None:
    """Parse SLURM_MEM_PER_NODE-style values to mebibytes (Slurm uses 1024-based G)."""
    if not value or not str(value).strip():
        return None
    raw = str(value).strip()
    m = _SLURM_MEM_RE.match(raw)
    if not m:
        return None
    n = int(m.group(1))
    suf = (m.group(2) or "M").upper()
    if suf == "M":
        return n
    if suf == "G":
        return n * 1024
    if suf == "T":
        return n * 1024 * 1024
    return None


def slurm_gpu_count() -> int | None:
    for key in ("SLURM_GPUS", "SLURM_JOB_GPUS", "SLURM_GPUS_ON_NODE"):
        raw = os.environ.get(key)
        if raw and str(raw).strip().isdigit():
            return int(raw)
    return None


def _load_train_resource_tier() -> str | None:
    reg_path = repo_root() / "runs" / "registry.yaml"
    if not reg_path.is_file():
        return None
    try:
        reg = yaml.safe_load(reg_path.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError):
        return None
    gate = (reg.get("tracks") or {}).get("A", {}).get("gate_readiness") or {}
    tier = gate.get("train_resource_tier")
    if tier is None or str(tier).strip() == "":
        return None
    return str(tier).strip()


def _allow_train_overcommit() -> bool:
    if os.environ.get("ALLOW_TRACK_A_TRAIN_OVERCOMMIT", "").strip() in ("1", "true", "TRUE", "yes"):
        return True
    return False


def _tier_spec(tier: str | None) -> dict[str, Any] | None:
    if not tier:
        return None
    return TRAIN_RESOURCE_TIERS.get(tier)


def _check_tier_allocation(
    *,
    tier: str,
    spec: dict[str, Any],
    partition: str,
    gpus: int | None,
    mem_mib: int | None,
) -> list[str]:
    errors: list[str] = []
    req_part = str(spec.get("partition", PRIMARY_TRAIN_PARTITION))
    if partition and partition != req_part:
        errors.append(f"train_resource_tier {tier!r} requires partition {req_part!r} (got {partition!r})")
    min_gpus = int(spec["min_gpus"])
    if gpus is None:
        errors.append(
            f"train_resource_tier {tier!r} requires >={min_gpus} GPU(s); SLURM_GPUS unset in job environment"
        )
    elif gpus < min_gpus:
        errors.append(
            f"train_resource_tier {tier!r} requires >={min_gpus} GPU(s) (SLURM_GPUS={gpus})"
        )
    min_mem = int(spec["min_mem_mib"])
    if mem_mib is None:
        errors.append(f"train_resource_tier {tier!r} requires --mem>={min_mem // 1024}G")
    elif mem_mib < min_mem:
        errors.append(
            f"train_resource_tier {tier!r} requires host RAM >={min_mem // 1024}G "
            f"(SLURM_MEM_PER_NODE ~{mem_mib // 1024}G)"
        )
    return errors


def check_slurm_train_resources() -> tuple[list[str], list[str]]:
    """
    Validate current Slurm allocation for TA.2 ridge train (papermill full Train.ipynb).

    Returns (errors, warnings). No-op when not inside a Slurm job (local laptop).
    """
    errors: list[str] = []
    warnings: list[str] = []

    job_id = os.environ.get("SLURM_JOB_ID")
    if not job_id:
        return errors, warnings

    partition = (os.environ.get("SLURM_JOB_PARTITION") or "").strip()
    mem_mib = parse_slurm_mem_mib(os.environ.get("SLURM_MEM_PER_NODE"))
    gpus = slurm_gpu_count()
    tier = _load_train_resource_tier()
    overcommit = _allow_train_overcommit()

    if partition and partition not in _TRAIN_ALLOWED_PARTITIONS:
        errors.append(
            f"partition {partition!r} not approved for TA.2 train "
            f"(use {PRIMARY_TRAIN_PARTITION} with approved train_resource_tier per registry)"
        )

    if mem_mib is None:
        warnings.append(
            "SLURM_MEM_PER_NODE unset — cannot verify RAM; ensure sbatch requests "
            "approved --mem for train_resource_tier (default production: gpuL_2gpu_240G)"
        )
    elif mem_mib < MIN_TRAIN_MEM_MIB:
        errors.append(
            f"requested memory ~{mem_mib // 1024}G MiB ({mem_mib}M) below minimum "
            f"{MIN_TRAIN_MEM_MIB // 1024}G (~{MIN_TRAIN_MEM_MIB}M) for MIRAGE ridge train "
            f"(pilot 26419488 OOM @ default gpuL ~10.7G). "
            f"Set registry train_resource_tier and matching #SBATCH --mem in track_a_train.sbatch"
        )

    tier_spec = _tier_spec(tier)
    if tier_spec:
        errors.extend(
            _check_tier_allocation(
                tier=tier,
                spec=tier_spec,
                partition=partition,
                gpus=gpus,
                mem_mib=mem_mib,
            )
        )
    elif not overcommit:
        on_per_gpu_cap = partition in _CSF_PER_GPU_CAP_PARTITIONS
        single_gpu = gpus is not None and gpus <= 1
        if on_per_gpu_cap and single_gpu:
            errors.append(
                "1×GPU train on CSF gpuL/gpuA cannot satisfy documented MIRAGE ridge host RAM "
                f"(paper {MIRAGE_PAPER_RAM_GIB}G; pilot 26419888 OOM @ 120G, MaxRSS ~110GB). "
                f"CSF Slurm caps 1×GPU host RAM at ~{CSF_SLURM_MAX_MEM_1GPU_MIB // 1024}M MiB. "
                "Set runs/registry.yaml → tracks.A.gate_readiness.train_resource_tier to an approved "
                f"tier (e.g. gpuL_2gpu_240G) or export ALLOW_TRACK_A_TRAIN_OVERCOMMIT=1 for investigator override."
            )
        elif on_per_gpu_cap and mem_mib is not None and mem_mib <= CSF_SLURM_MAX_MEM_1GPU_MIB:
            if DOCUMENTED_RIDGE_EXCEEDS_1GPU_CAP_MIB > CSF_SLURM_MAX_MEM_1GPU_MIB:
                warnings.append(
                    "host RAM request is within 1×GPU Slurm cap but documented ridge need exceeds that cap; "
                    "expect OOM unless MIRAGE ridge footprint is lower than paper cluster"
                )

    if mem_mib is not None and mem_mib < CSF_GPU_MAX_MEM_PER_GPU_MIB - 4096 and not tier_spec:
        warnings.append(
            f"requested host RAM ~{mem_mib // 1024}G below CSF per-GPU ceiling ~125G; "
            f"MIRAGE paper used {MIRAGE_PAPER_RAM_GIB}G — ridge may still OOM"
        )

    if (
        mem_mib is not None
        and gpus is not None
        and gpus >= 2
        and mem_mib > CSF_SLURM_MAX_MEM_2GPU_MIB
        and partition == PRIMARY_TRAIN_PARTITION
    ):
        errors.append(
            f"requested ~{mem_mib // 1024}G exceeds CSF 2×gpuL Slurm cap "
            f"~{CSF_SLURM_MAX_MEM_2GPU_MIB // 1024}M MiB; use gpuL_4gpu_500G tier or lower --mem"
        )

    if mem_mib is not None and MIRAGE_PAPER_RAM_GIB * 1024 > mem_mib:
        warnings.append(
            f"MIRAGE paper ridge train used ~{MIRAGE_PAPER_RAM_GIB}G host RAM; this job requests "
            f"~{mem_mib // 1024}G — CSF gpu tiers max ~125G/GPU (see docs/CSF/nvidia_gpu_jobs.md)"
        )

    return errors, warnings


def check_slurm_train_resources_offline() -> tuple[list[str], list[str]]:
    """WARN when not in Slurm if registry tier/documents cannot fit 1×gpuL (verify-runtime smoke)."""
    errors: list[str] = []
    warnings: list[str] = []
    if os.environ.get("SLURM_JOB_ID"):
        return errors, warnings
    tier = _load_train_resource_tier()
    if tier:
        if tier not in TRAIN_RESOURCE_TIERS:
            warnings.append(f"registry train_resource_tier {tier!r} is not in TRAIN_RESOURCE_TIERS")
        return errors, warnings
    if not _allow_train_overcommit():
        warnings.append(
            "track A train: registry gate_readiness.train_resource_tier unset — "
            "1×gpuL @ 120G blocked by policy (pilot 26419888 OOM); set tier gpuL_2gpu_240G before submit"
        )
    return errors, warnings


def require_train_slurm_resources() -> int:
    errors, warnings = check_slurm_train_resources()
    for msg in warnings:
        print(f"WARN: {msg}", file=sys.stderr)
    for msg in errors:
        print(f"FAIL: {msg}", file=sys.stderr)
    if errors:
        return 1
    if os.environ.get("SLURM_JOB_ID"):
        part = os.environ.get("SLURM_JOB_PARTITION", "?")
        mem = os.environ.get("SLURM_MEM_PER_NODE", "?")
        gpus = slurm_gpu_count()
        print(
            f"OK: Slurm train resource check "
            f"(partition={part}, SLURM_MEM_PER_NODE={mem}, SLURM_GPUS={gpus})"
        )
    return 0


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Track A Slurm train resource policy (B16)")
    parser.add_argument(
        "--require",
        choices=("train",),
        help="Exit non-zero if current Slurm allocation is insufficient for TA.2 train",
    )
    args = parser.parse_args(argv)
    if args.require == "train":
        return require_train_slurm_resources()
    parser.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())