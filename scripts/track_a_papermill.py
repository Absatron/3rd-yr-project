#!/usr/bin/env python3
"""Execute a vendored Track A notebook (papermill) with path overrides via an ephemeral copy."""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

from mirage_ablation.track_a.metrics_aggregate import aggregate_subject
from mirage_ablation.track_a.paths import load_track_a_paths


def _model_name(template: str, subj: int) -> str:
    return template.format(subj=subj)


def _patch_interactive_cell(source: str, *, model_name: str, jupyter_args: str) -> str:
    """Rewrite hardcoded interactive defaults in a notebook cell (ephemeral copy only)."""
    source = re.sub(
        r'model_name\s*=\s*"[^"]*"',
        f'model_name = "{model_name}"',
        source,
        count=1,
    )
    escaped = jupyter_args.replace("\\", "\\\\").replace('"', '\\"')
    source = re.sub(
        r'jupyter_args\s*=\s*f"[^"]*"(?:\s*\\\s*\n\s*"[^"]*")*',
        f'jupyter_args = "{escaped}"',
        source,
        count=1,
        flags=re.DOTALL,
    )
    return source


def _prepare_notebook_copy(src: Path, *, model_name: str, jupyter_args: str) -> Path:
    nb = json.loads(src.read_text())
    for cell in nb.get("cells", []):
        if cell.get("cell_type") != "code":
            continue
        text = "".join(cell.get("source", []))
        if "jupyter_args" in text and "utils.is_interactive()" in text:
            patched = _patch_interactive_cell(
                text,
                model_name=model_name,
                jupyter_args=jupyter_args,
            )
            cell["source"] = [line + "\n" for line in patched.splitlines(keepends=False)]
            if patched.endswith("\n"):
                cell["source"][-1] = cell["source"][-1].rstrip("\n") + "\n"
            break
    else:
        raise RuntimeError(f"could not locate interactive config cell in {src}")
    handle = tempfile.NamedTemporaryFile(
        mode="w",
        suffix=".ipynb",
        delete=False,
        encoding="utf-8",
    )
    json.dump(nb, handle, indent=1)
    handle.close()
    return Path(handle.name)


def main() -> int:
    parser = argparse.ArgumentParser(description="Track A notebook runner")
    parser.add_argument(
        "notebook",
        choices=["train", "inference", "eval"],
        help="Which vendored notebook stage to run",
    )
    parser.add_argument("--subject", type=int, required=True)
    parser.add_argument("--config", type=Path, default=Path("configs/track_a/gate_run.yaml"))
    parser.add_argument("--output", type=Path, help="Executed notebook output path")
    parser.add_argument("--dry-run", action="store_true", help="Print papermill command only")
    args = parser.parse_args()

    paths = load_track_a_paths()
    cfg = yaml.safe_load(args.config.read_text())
    subj = args.subject
    sessions = {1: 40, 2: 40, 5: 40, 7: 40}.get(subj, 40)
    data_path = str(paths.mirage_notebook_data_path)
    cache_dir = str(paths.scratch_root / "cache/track_a")
    os.makedirs(cache_dir, exist_ok=True)

    nb_map = {
        "train": paths.home_repo / "track_a" / "Train.ipynb",
        "inference": paths.home_repo / "track_a" / "recon_inference_mi.ipynb",
        "eval": paths.home_repo / "track_a" / "final_evaluations_multi_mi.ipynb",
    }
    notebook = nb_map[args.notebook]
    if not notebook.is_file():
        print(f"FAIL: missing notebook {notebook}", file=sys.stderr)
        return 1

    train_cfg = cfg.get("train", {})
    model_name = _model_name(train_cfg.get("model_name_template", "s12_subj{subj:02d}"), subj)
    mirage_src = paths.mirage_src
    out_root = paths.reproduction_gate_root
    out_root.mkdir(parents=True, exist_ok=True)
    default_out = out_root / "notebooks" / f"{args.notebook}_subj{subj:02d}.ipynb"
    output_nb = args.output or default_out
    output_nb.parent.mkdir(parents=True, exist_ok=True)

    if args.notebook == "train":
        jupyter_args = (
            f"--data_path={data_path} "
            f"--cache_dir={cache_dir} "
            f"--model_name={model_name} "
            f"--batch_size={train_cfg.get('batch_size', 64)} "
            f"--no-multi_subject --subj={subj} --num_sessions={sessions} "
            f"--dual_guidance --prompt_recon "
            f"--caption_type {train_cfg.get('caption_type', 'medium')}"
        )
    elif args.notebook == "inference":
        mode = cfg.get("inference", {}).get("mode", "imagery")
        jupyter_args = (
            f"--data_path={data_path} "
            f"--cache_dir={cache_dir} "
            f"--model_name={model_name} "
            f"--subj={subj} "
            f"--mode {mode}"
        )
    else:
        ev = cfg.get("eval", {})
        mode = ev.get("mode", "imagery")
        recons = f"evals/{model_name}/{model_name}_all_recons_{mode}.pt"
        jupyter_args = (
            f"--model_name={model_name} "
            f"--subj={subj} "
            f"--data_path={data_path} "
            f"--cache_dir={cache_dir} "
            f"--all_recons_path={recons} "
            f"--mode {mode} "
            f"--criteria={ev.get('criteria', 'all')} "
            f"--imagery_data_path={data_path}"
        )

    tmp_nb = _prepare_notebook_copy(
        notebook,
        model_name=model_name,
        jupyter_args=jupyter_args,
    )
    env = os.environ.copy()
    env["PYTHONPATH"] = f"{mirage_src}:{env.get('PYTHONPATH', '')}"
    cmd = [
        sys.executable,
        "-m",
        "papermill",
        str(tmp_nb),
        str(output_nb),
        "-k",
        "python3",
        "--cwd",
        str(mirage_src),
    ]
    print("Running:", " ".join(cmd))
    if args.dry_run:
        tmp_nb.unlink(missing_ok=True)
        return 0
    try:
        completed = subprocess.run(cmd, cwd=mirage_src, env=env, check=False)
        rc = int(completed.returncode)
        if rc == 0 and args.notebook == "eval":
            try:
                table_path = aggregate_subject(subj, paths=paths, gate_run=args.config)
                print(f"Aggregated metrics -> {table_path}")
            except (FileNotFoundError, ValueError) as exc:
                print(f"FAIL: metrics aggregation after eval: {exc}", file=sys.stderr)
                return 1
        return rc
    finally:
        tmp_nb.unlink(missing_ok=True)


if __name__ == "__main__":
    raise SystemExit(main())