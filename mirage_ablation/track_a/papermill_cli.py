"""CLI: run Track A gate notebooks via papermill (python -m mirage_ablation.track_a.papermill_cli)."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from mirage_ablation.track_a.gate_env import apply_gate_pythonpath
from mirage_ablation.track_a.metrics_aggregate import aggregate_subject
from mirage_ablation.track_a.notebook_runner import prepare_stage_notebook
from mirage_ablation.track_a.paths import load_track_a_paths


def main(argv: list[str] | None = None) -> int:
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
    args = parser.parse_args(argv)

    paths = load_track_a_paths()
    subj = args.subject
    tmp_nb, _model_name, _jupyter_args, paths = prepare_stage_notebook(
        args.notebook,
        subj=subj,
        config_path=args.config,
        paths=paths,
    )
    out_root = paths.reproduction_gate_root
    out_root.mkdir(parents=True, exist_ok=True)
    default_out = out_root / "notebooks" / f"{args.notebook}_subj{subj:02d}.ipynb"
    output_nb = args.output or default_out
    output_nb.parent.mkdir(parents=True, exist_ok=True)

    env = apply_gate_pythonpath()
    mirage_src = paths.mirage_src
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