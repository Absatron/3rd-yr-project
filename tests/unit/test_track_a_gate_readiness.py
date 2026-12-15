"""Track A L5 smoke registry gate (R3 — 2026-12-14 policy)."""

from __future__ import annotations

from pathlib import Path
from unittest import mock

from mirage_ablation.track_a import gate_readiness as gr


def test_check_smoke_gate_fails_when_smoke_pass_false(tmp_path: Path) -> None:
    reg = {
        "tracks": {
            "A": {
                "gate_readiness": {
                    "smoke_pass": False,
                    "smoke_job_id": 1,
                    "smoke_git_commit": "abc",
                }
            }
        }
    }
    with mock.patch.object(gr, "_load_registry", return_value=reg):
        errors, _ = gr.check_smoke_gate()
    assert any("smoke_pass" in e for e in errors)


def test_check_smoke_gate_fails_stale_commit_without_waiver(tmp_path: Path) -> None:
    reg = {
        "tracks": {
            "A": {
                "gate_readiness": {
                    "smoke_pass": True,
                    "smoke_job_id": 26419361,
                    "smoke_git_commit": "deadbeef",
                }
            }
        }
    }
    with mock.patch.object(gr, "_load_registry", return_value=reg):
        with mock.patch.object(gr, "current_git_head", return_value="ba33483fullsha00000000000000000000000000"):
            errors, _ = gr.check_smoke_gate()
    assert any("smoke_git_commit" in e for e in errors)


def test_check_smoke_gate_passes_matching_commit_prefix(tmp_path: Path) -> None:
    head = "ba33483abc123def4567890123456789012345678"
    reg = {
        "tracks": {
            "A": {
                "gate_readiness": {
                    "smoke_pass": True,
                    "smoke_job_id": 26419361,
                    "smoke_git_commit": "ba33483",
                }
            }
        }
    }
    with mock.patch.object(gr, "_load_registry", return_value=reg):
        with mock.patch.object(gr, "current_git_head", return_value=head):
            errors, warnings = gr.check_smoke_gate()
    assert not errors