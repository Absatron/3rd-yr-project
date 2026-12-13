"""Track A Slurm train resource policy (B16 OOM remediation)."""

from __future__ import annotations

from unittest import mock

from mirage_ablation.track_a.slurm_resources import (
    MIN_TRAIN_MEM_MIB,
    check_slurm_train_resources,
    parse_slurm_mem_mib,
    require_train_slurm_resources,
)


def test_parse_slurm_mem_mib() -> None:
    assert parse_slurm_mem_mib("10730M") == 10730
    assert parse_slurm_mem_mib("480G") == 480 * 1024
    assert parse_slurm_mem_mib(None) is None


def test_check_skips_without_slurm_job() -> None:
    with mock.patch.dict("os.environ", {}, clear=True):
        errors, warnings = check_slurm_train_resources()
    assert errors == []
    assert warnings == []


def test_check_fails_low_memory_gpuL() -> None:
    env = {
        "SLURM_JOB_ID": "26419488",
        "SLURM_JOB_PARTITION": "gpuL",
        "SLURM_MEM_PER_NODE": "10730M",
    }
    with mock.patch.dict("os.environ", env, clear=True):
        errors, _ = check_slurm_train_resources()
    assert any("26419488" in e or "minimum" in e.lower() for e in errors)
    assert len(errors) >= 1


def test_check_passes_120G_gpuL() -> None:
    env = {
        "SLURM_JOB_ID": "1",
        "SLURM_JOB_PARTITION": "gpuL",
        "SLURM_MEM_PER_NODE": "120G",
    }
    with mock.patch.dict("os.environ", env, clear=True):
        errors, warnings = check_slurm_train_resources()
    assert errors == []
    assert any("MIRAGE" in w for w in warnings)


def test_require_train_exit_code() -> None:
    env = {
        "SLURM_JOB_ID": "1",
        "SLURM_JOB_PARTITION": "gpuL",
        "SLURM_MEM_PER_NODE": "480G",
    }
    with mock.patch.dict("os.environ", env, clear=True):
        assert require_train_slurm_resources() == 0