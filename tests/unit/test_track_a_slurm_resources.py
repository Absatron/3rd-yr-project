"""Track A Slurm train resource policy (B16 OOM remediation, B16.2 tier policy)."""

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
        "SLURM_GPUS": "1",
    }
    with mock.patch.dict("os.environ", env, clear=True):
        errors, _ = check_slurm_train_resources()
    assert any("minimum" in e.lower() for e in errors)
    assert len(errors) >= 1


def test_check_fails_1gpu_120G_without_tier_or_overcommit() -> None:
    env = {
        "SLURM_JOB_ID": "26419888",
        "SLURM_JOB_PARTITION": "gpuL",
        "SLURM_MEM_PER_NODE": "120G",
        "SLURM_GPUS": "1",
    }
    with mock.patch.dict("os.environ", env, clear=True):
        with mock.patch(
            "mirage_ablation.track_a.slurm_resources._load_train_resource_tier",
            return_value=None,
        ):
            errors, _ = check_slurm_train_resources()
    assert any("26419888" in e or "1×GPU" in e or "ALLOW_TRACK_A_TRAIN_OVERCOMMIT" in e for e in errors)


def test_check_passes_2gpu_240G_with_tier() -> None:
    env = {
        "SLURM_JOB_ID": "1",
        "SLURM_JOB_PARTITION": "gpuL",
        "SLURM_MEM_PER_NODE": "240G",
        "SLURM_GPUS": "2",
    }
    with mock.patch.dict("os.environ", env, clear=True):
        with mock.patch(
            "mirage_ablation.track_a.slurm_resources._load_train_resource_tier",
            return_value="gpuL_2gpu_240G",
        ):
            errors, warnings = check_slurm_train_resources()
    assert errors == []
    assert any("MIRAGE" in w for w in warnings)


def test_overcommit_allows_1gpu_120G() -> None:
    env = {
        "SLURM_JOB_ID": "1",
        "SLURM_JOB_PARTITION": "gpuL",
        "SLURM_MEM_PER_NODE": "120G",
        "SLURM_GPUS": "1",
        "ALLOW_TRACK_A_TRAIN_OVERCOMMIT": "1",
    }
    with mock.patch.dict("os.environ", env, clear=True):
        with mock.patch(
            "mirage_ablation.track_a.slurm_resources._load_train_resource_tier",
            return_value=None,
        ):
            errors, _ = check_slurm_train_resources()
    assert not any("1×GPU" in e for e in errors)


def test_require_train_exit_code_high_mem_single_gpu() -> None:
    env = {
        "SLURM_JOB_ID": "1",
        "SLURM_JOB_PARTITION": "gpuL",
        "SLURM_MEM_PER_NODE": "480G",
        "SLURM_GPUS": "1",
        "ALLOW_TRACK_A_TRAIN_OVERCOMMIT": "1",
    }
    with mock.patch.dict("os.environ", env, clear=True):
        with mock.patch(
            "mirage_ablation.track_a.slurm_resources._load_train_resource_tier",
            return_value=None,
        ):
            assert require_train_slurm_resources() == 0