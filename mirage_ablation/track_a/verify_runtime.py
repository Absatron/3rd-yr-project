"""Track A verify-runtime: import probes + notebook argv smoke (B16)."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from mirage_ablation.config.paths import repo_root
from mirage_ablation.track_a.gate_env import apply_gate_pythonpath
from mirage_ablation.track_a.notebook_runner import (
    NOTEBOOK_SMOKE_STOP_CELL,
    prepare_stage_notebook,
)
from mirage_ablation.track_a.paths import load_track_a_paths
from mirage_ablation.track_a.slurm_resources import (
    check_slurm_train_resources,
    check_slurm_train_resources_offline,
)

_IMPORT_MODULES = [
    "mirage_ablation.track_a.gate_env",
    "mirage_ablation.track_a.notebook_runner",
    "mirage_ablation.track_a.papermill_cli",
    "mirage_ablation.track_a.verify_runtime",
    "evaluation.reproduction_gate",
    "papermill",
]

_REQUIREMENTS_TRACK_A = "requirements-track-a.txt"
_LOCK_PATH = Path("configs/environments/track_a.lock")
_FREEZE_EQ = re.compile(r"^([A-Za-z0-9_.-]+)==(.+)$")


def _norm_pkg(name: str) -> str:
    return name.strip().lower().replace("_", "-")


def check_papermill_requirements_lock_parity() -> list[str]:
    """Ensure papermill is declared in requirements and present in post-freeze lock when frozen."""
    errors: list[str] = []
    req_path = repo_root() / _REQUIREMENTS_TRACK_A
    if not req_path.is_file():
        errors.append(f"missing {_REQUIREMENTS_TRACK_A}")
        return errors
    req_text = req_path.read_text()
    if "papermill" not in req_text.lower():
        errors.append("papermill not listed in requirements-track-a.txt")
    lock_path = repo_root() / _LOCK_PATH
    if not lock_path.is_file():
        errors.append(f"missing {_LOCK_PATH}")
        return errors
    lock_lines = [
        ln.strip()
        for ln in lock_path.read_text().splitlines()
        if ln.strip() and not ln.strip().startswith("#")
    ]
    if not lock_lines:
        print("WARN: track_a.lock has no freeze lines — papermill lock parity deferred (pre-freeze)")
        return errors
    lock_pkgs = {_norm_pkg(m.group(1)) for ln in lock_lines if (m := _FREEZE_EQ.match(ln))}
    if "papermill" not in lock_pkgs:
        errors.append(
            "papermill missing from post-freeze track_a.lock "
            "(re-run create_track_a_env.sbatch or pip install papermill and refresh lock on CSF)"
        )
    return errors


def probe_imports() -> list[str]:
    errors: list[str] = []
    for mod in _IMPORT_MODULES:
        try:
            __import__(mod)
        except ImportError as exc:
            errors.append(f"import {mod}: {exc}")
    return errors


def run_notebook_smoke(
    stage: str,
    *,
    subj: int,
    timeout_s: int = 600,
    train_stop_cell: int | None = None,
) -> str | None:
    """Execute vendored notebook through smoke stop cell; return error message or None."""
    import nbformat
    from nbclient import NotebookClient
    from nbclient.exceptions import CellExecutionError

    tmp_nb = None
    try:
        tmp_nb, _model_name, jupyter_args, paths = prepare_stage_notebook(stage, subj=subj)
        stop = train_stop_cell if stage == "train" and train_stop_cell is not None else NOTEBOOK_SMOKE_STOP_CELL[stage]
        nb = nbformat.read(tmp_nb, as_version=4)
        nb.cells = nb.cells[: stop + 1]
        env = apply_gate_pythonpath()
        client = NotebookClient(
            nb,
            timeout=timeout_s,
            kernel_name="python3",
            resources={"metadata": {"path": str(paths.mirage_src)}},
            env=env,
        )
        client.execute()
        print(f"OK: notebook smoke {stage} subj{subj} through cell {stop} (jupyter_args={jupyter_args!r})")
        return None
    except CellExecutionError as exc:
        return f"notebook smoke {stage}: {exc}"
    except Exception as exc:  # noqa: BLE001 — surface smoke failures to operator
        return f"notebook smoke {stage}: {exc}"
    finally:
        if tmp_nb is not None:
            Path(tmp_nb).unlink(missing_ok=True)


def verify_runtime(
    *,
    subj: int = 1,
    skip_notebook_smoke: bool = False,
    check_train_slurm_mem: bool = False,
    notebook_smoke_train_through: int | None = None,
) -> int:
    if check_train_slurm_mem:
        print("=== verify-runtime phase: slurm train resources ===")
        slurm_errors, slurm_warnings = check_slurm_train_resources()
        for msg in slurm_warnings:
            print(f"WARN: {msg}", file=sys.stderr)
        for msg in slurm_errors:
            print(f"FAIL: {msg}", file=sys.stderr)
        if slurm_errors:
            return 1
        if os.environ.get("SLURM_JOB_ID"):
            print("OK: slurm train memory policy")

    off_errors, off_warnings = check_slurm_train_resources_offline()
    for msg in off_warnings:
        print(f"WARN: {msg}", file=sys.stderr)
    for msg in off_errors:
        print(f"FAIL: {msg}", file=sys.stderr)
    if check_train_slurm_mem and off_errors:
        return 1

    print("=== verify-runtime phase: requirements / lock ===")
    errors = check_papermill_requirements_lock_parity()
    for err in errors:
        print(f"FAIL: {err}", file=sys.stderr)

    print("=== verify-runtime phase: import probes ===")
    errors.extend(probe_imports())
    for err in errors:
        print(f"FAIL: {err}", file=sys.stderr)
    if errors:
        return 1
    for mod in _IMPORT_MODULES:
        print(f"OK: import {mod}")

    lock_path = repo_root() / _LOCK_PATH
    if lock_path.is_file():
        try:
            rc = subprocess.run(
                [sys.executable, str(repo_root() / "scripts/track_a_lock_verify.py")],
                check=False,
            ).returncode
            if rc != 0:
                print("FAIL: track_a_lock_verify.py", file=sys.stderr)
                return rc
        except OSError as exc:
            print(f"FAIL: lock verify: {exc}", file=sys.stderr)
            return 1

    if skip_notebook_smoke:
        print("SKIP: notebook smoke (--skip-notebook-smoke)")
    else:
        print("=== verify-runtime phase: notebook argv smoke ===")
        train_stop = notebook_smoke_train_through
        if train_stop is not None:
            part = (os.environ.get("SLURM_JOB_PARTITION") or "").strip()
            if part and part not in ("serial", "multicore", "multicore_small"):
                print(
                    f"WARN: --notebook-smoke-train-through {train_stop} on partition {part!r}; "
                    "train cells >8 need GPU for embedder init",
                    file=sys.stderr,
                )
        for stage in ("train", "inference", "eval"):
            err = run_notebook_smoke(
                stage,
                subj=subj,
                train_stop_cell=train_stop if stage == "train" else None,
            )
            if err:
                print(f"FAIL: {err}", file=sys.stderr)
                return 1

    record = {
        "step": "verify-runtime",
        "status": "pass",
        "smoke_subject": subj,
        "finished_at": datetime.now(timezone.utc).isoformat(),
    }
    out = repo_root() / "runs/track_a_gate/verify_runtime_latest.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=2) + "\n")
    print(f"Wrote {out}")
    print("=== verify-runtime PASS ===")
    return 0


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Track A runtime readiness (B16)")
    parser.add_argument("--subject", type=int, default=1, help="Subject for notebook smoke")
    parser.add_argument(
        "--skip-notebook-smoke",
        action="store_true",
        help="Import/lock checks only (fast dev)",
    )
    parser.add_argument(
        "--check-train-slurm-mem",
        action="store_true",
        help="FAIL if inside Slurm with insufficient RAM for TA.2 train (gpuL --mem>=100G)",
    )
    parser.add_argument(
        "--notebook-smoke-train-through",
        type=int,
        default=None,
        metavar="N",
        help="Override Train.ipynb smoke stop cell (default NOTEBOOK_SMOKE_STOP_CELL); >8 needs GPU",
    )
    args = parser.parse_args(argv)
    load_track_a_paths()  # fail fast if paths.yaml missing
    return verify_runtime(
        subj=args.subject,
        skip_notebook_smoke=args.skip_notebook_smoke,
        check_train_slurm_mem=args.check_train_slurm_mem,
        notebook_smoke_train_through=args.notebook_smoke_train_through,
    )


if __name__ == "__main__":
    raise SystemExit(main())