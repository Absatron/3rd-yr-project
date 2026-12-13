"""CLI: materialise and preflight Track A mirage_dataset."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from mirage_ablation.config.paths import runs_dir
from mirage_ablation.track_a.acquire_stimuli import (
    copy_stimuli_into_dir,
    download_umn_imagery_stimuli,
    staging_root_for_nsd_imagery_hf,
)
from mirage_ablation.track_a.materialise import materialise_mirage_dataset, write_materialise_report
from mirage_ablation.track_a.paths import load_track_a_paths
from mirage_ablation.track_a.preflight import format_preflight_table, run_preflight


def _cmd_materialise(args: argparse.Namespace) -> int:
    paths = load_track_a_paths()
    subjects = tuple(int(s) for s in args.subjects) if args.subjects else None
    report = materialise_mirage_dataset(
        paths,
        subjects=subjects,
        external_stimuli_root=args.external_stimuli_root,
        skip_stimuli=args.skip_stimuli,
        skip_hf_stimuli_download=args.skip_hf_stimuli,
    )
    out_dir = args.report_dir or (runs_dir() / "track_a_gate")
    written = write_materialise_report(report, Path(out_dir))
    print(f"Wrote {written}")
    for line in report.symlinks:
        print(f"symlink: {line}")
    for line in report.exports:
        print(f"export: {line}")
    for key, val in report.stimuli_acquired.items():
        print(f"stimulus {key}: {val}")
    if report.errors:
        for err in report.errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1
    return 0


def _cmd_acquire_stimuli(args: argparse.Namespace) -> int:
    paths = load_track_a_paths()
    assets = paths.stimulus_assets
    staging = args.staging_root or staging_root_for_nsd_imagery_hf()
    report = download_umn_imagery_stimuli(
        staging,
        repo_id=assets.get("repo_id", "reesekneeland/umn-imagery"),
        revision=args.revision or assets.get("umn_imagery_revision") or None,
    )
    for name, digest in report.sha256.items():
        print(f"sha256 {name}: {digest}")
    print(f"revision: {report.revision}")
    if args.dest_dir:
        copied = copy_stimuli_into_dir(staging, Path(args.dest_dir))
        for name, note in copied.items():
            print(f"copied {name}: {note}")
    if report.errors:
        for err in report.errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1
    return 0


def _cmd_preflight(args: argparse.Namespace) -> int:
    paths = load_track_a_paths()
    result = run_preflight(paths)
    print(format_preflight_table(result))
    return 0 if result.passed else 2


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m mirage_ablation.track_a")
    sub = parser.add_subparsers(dest="command", required=True)

    mat = sub.add_parser("materialise", help="Build scratch data/mirage_dataset from S1–S4")
    mat.add_argument(
        "--subjects",
        nargs="+",
        type=int,
        help="Gate subjects (default: configs/track_a/paths.yaml gate_scope)",
    )
    mat.add_argument(
        "--external-stimuli-root",
        type=Path,
        help="Optional tree containing imagery_stimuli_18.pt / nsdimagery_stimuli.pkl3",
    )
    mat.add_argument("--skip-stimuli", action="store_true", help="Skip stimulus acquisition")
    mat.add_argument(
        "--skip-hf-stimuli",
        action="store_true",
        help="Do not download reesekneeland/umn-imagery when files are missing",
    )
    mat.add_argument("--report-dir", type=Path)
    mat.set_defaults(func=_cmd_materialise)

    acq = sub.add_parser(
        "acquire-stimuli",
        help="Download imagery_stimuli_18.pt from Hugging Face umn-imagery dataset",
    )
    acq.add_argument(
        "--staging-root",
        type=Path,
        help="HF staging directory (default: data/raw/nsd_imagery_hf under scratch)",
    )
    acq.add_argument(
        "--dest-dir",
        type=Path,
        help="Optional mirage_dataset .../nsddata_stimuli/stimuli copy target",
    )
    acq.add_argument(
        "--revision",
        help="HF revision (default: paths.yaml stimulus_assets.umn_imagery_revision)",
    )
    acq.set_defaults(func=_cmd_acquire_stimuli)

    pre = sub.add_parser("preflight", help="Verify mirage_dataset layout on scratch")
    pre.set_defaults(func=_cmd_preflight)

    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())