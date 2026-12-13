"""Track A Slurm resource policy (B16 train OOM — job 26419488)."""

from __future__ import annotations

import os
import re
import sys

# Execution plan § CSF3: MIRAGE paper cites ~512 GB host RAM; CSF gpuL caps at ~125 GB per GPU
# (docs/CSF/nvidia_gpu_jobs.md). Pilot 26419488 OOM @ default ~10.7G before ridge cell 9.
MIN_TRAIN_MEM_MIB = 100_000  # ~98 GiB — fail below this (default gpuL ~10G is insufficient)
CSF_GPU_MAX_MEM_PER_GPU_MIB = 125 * 1024  # 128000 — L40S / A100 host RAM per GPU on CSF
MIRAGE_PAPER_RAM_GIB = 512
RECOMMENDED_TRAIN_MEM = "120G"  # under CSF 125G/gpu cap; use --mem-per-gpu=120G if preferred
PRIMARY_TRAIN_PARTITION = "gpuL"
_GPU_HIGHMEM_PARTITIONS = frozenset({"gpuH", "gpuH_short", "gpuHNVL", "gpuA", "gpuA40GB"})
_TRAIN_ALLOWED_PARTITIONS = frozenset({PRIMARY_TRAIN_PARTITION}) | _GPU_HIGHMEM_PARTITIONS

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

    if partition and partition not in _TRAIN_ALLOWED_PARTITIONS:
        errors.append(
            f"partition {partition!r} not approved for TA.2 train "
            f"(use {PRIMARY_TRAIN_PARTITION} with --mem={RECOMMENDED_TRAIN_MEM} per execution plan § CSF3)"
        )

    if mem_mib is None:
        warnings.append(
            "SLURM_MEM_PER_NODE unset — cannot verify RAM; ensure sbatch requests "
            f"--mem={RECOMMENDED_TRAIN_MEM} on {PRIMARY_TRAIN_PARTITION}"
        )
    elif mem_mib < MIN_TRAIN_MEM_MIB:
        errors.append(
            f"requested memory ~{mem_mib // 1024}G MiB ({mem_mib}M) below minimum "
            f"{MIN_TRAIN_MEM_MIB // 1024}G (~{MIN_TRAIN_MEM_MIB}M) for MIRAGE ridge train "
            f"(pilot 26419488 OOM @ default gpuL ~10.7G). "
            f"Add #SBATCH --mem={RECOMMENDED_TRAIN_MEM} to scripts/csf/track_a_train.sbatch "
            f"(CSF gpuL max ~125G per GPU; docs/CSF/nvidia_gpu_jobs.md)"
        )
    elif mem_mib < CSF_GPU_MAX_MEM_PER_GPU_MIB - 4096:
        warnings.append(
            f"requested host RAM ~{mem_mib // 1024}G below CSF per-GPU ceiling ~125G; "
            f"MIRAGE paper used {MIRAGE_PAPER_RAM_GIB}G — ridge may still OOM; "
            f"if so request multiple GPUs + proportional --mem or himem (no GPU) per CSF policy"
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
        print(f"OK: Slurm train resource check (partition={part}, SLURM_MEM_PER_NODE={mem})")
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