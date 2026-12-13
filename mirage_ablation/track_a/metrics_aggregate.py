"""Aggregate MIRAGE eval TSV tables into TA.5 reconstruction_table.csv."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import pandas as pd
import yaml

from mirage_ablation.track_a.paths import TrackAPaths, load_track_a_paths

_GATE_METRIC_COLUMNS = ("PixCorr", "SSIM", "CLIP")
_DROP_COLUMNS = frozenset({"sample", "repetition", "unnamed: 0"})
_SUBJ_FROM_MODEL = re.compile(r"subj(\d+)", re.IGNORECASE)


def model_name_from_template(template: str, subj: int) -> str:
    return template.format(subj=subj)


def model_table_basename(model_name: str, mode: str) -> str:
    return f"{model_name}_all_recons_{mode}"


def parse_subject_from_model_name(model_name: str) -> int | None:
    match = _SUBJ_FROM_MODEL.search(model_name)
    if not match:
        return None
    return int(match.group(1))


def mirage_metrics_tsv_path(
    tables_dir: Path,
    *,
    model_name: str,
    mode: str,
) -> Path:
    return tables_dir / f"{model_table_basename(model_name, mode)}.csv"


def reconstruction_table_path(paths: TrackAPaths) -> Path:
    return paths.reproduction_gate_root / "metrics" / "reconstruction_table.csv"


def _normalize_header(name: object) -> str:
    return str(name).strip().lower().replace(" ", "_")


def read_mirage_metrics_tsv(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, sep="\t")
    df.columns = [_normalize_header(c) for c in df.columns]
    rename = {
        "pixcorr": "PixCorr",
        "ssim": "SSIM",
        "clip": "CLIP",
    }
    for key, target in rename.items():
        if key in df.columns:
            df = df.rename(columns={key: target})
    return df


def mean_gate_metrics(df: pd.DataFrame) -> dict[str, float]:
    work = df.copy()
    drop = [c for c in work.columns if _normalize_header(c) in _DROP_COLUMNS]
    if drop:
        work = work.drop(columns=drop, errors="ignore")
    missing = [c for c in _GATE_METRIC_COLUMNS if c not in work.columns]
    if missing:
        raise ValueError(f"MIRAGE metrics TSV missing columns: {missing}")
    means = work[list(_GATE_METRIC_COLUMNS)].mean(numeric_only=True)
    return {col: float(means[col]) for col in _GATE_METRIC_COLUMNS}


def upsert_subject_row(
    table_path: Path,
    *,
    subject: int,
    metrics: dict[str, float],
) -> None:
    row = {"subject": subject, **metrics}
    if table_path.is_file():
        existing = pd.read_csv(table_path)
        existing = existing[existing["subject"] != subject]
        out = pd.concat([existing, pd.DataFrame([row])], ignore_index=True)
    else:
        out = pd.DataFrame([row])
    out = out.sort_values("subject").reset_index(drop=True)
    table_path.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(table_path, index=False)


def resolve_tables_dir(paths: TrackAPaths, eval_cfg: dict) -> Path:
    custom = eval_cfg.get("tables_dir")
    if custom:
        path = Path(str(custom))
        if not path.is_absolute():
            path = paths.mirage_src / path
        return path
    subdir = eval_cfg.get("tables_subdir", "tables")
    return paths.mirage_src / subdir


def aggregate_subject(
    subj: int,
    *,
    paths: TrackAPaths | None = None,
    gate_run: Path | None = None,
) -> Path:
    paths = paths or load_track_a_paths()
    cfg_path = gate_run or Path("configs/track_a/gate_run.yaml")
    cfg = yaml.safe_load(cfg_path.read_text())
    train_template = cfg.get("train", {}).get(
        "model_name_template", "s12_subj{subj:02d}_40sess_combined"
    )
    eval_cfg = cfg.get("eval", {})
    mode = eval_cfg.get("mode", "imagery")
    model_name = model_name_from_template(train_template, subj)
    tables_dir = resolve_tables_dir(paths, eval_cfg)
    tsv = mirage_metrics_tsv_path(tables_dir, model_name=model_name, mode=mode)
    if not tsv.is_file():
        raise FileNotFoundError(f"MIRAGE eval table missing: {tsv}")
    parsed = parse_subject_from_model_name(model_name)
    if parsed is not None and parsed != subj:
        raise ValueError(
            f"subject {subj} disagrees with model_name {model_name!r} (parsed {parsed})"
        )
    metrics = mean_gate_metrics(read_mirage_metrics_tsv(tsv))
    out = reconstruction_table_path(paths)
    upsert_subject_row(out, subject=subj, metrics=metrics)
    return out


def aggregate_all_subjects(
    *,
    paths: TrackAPaths | None = None,
    gate_run: Path | None = None,
) -> Path:
    paths = paths or load_track_a_paths()
    cfg_path = gate_run or Path("configs/track_a/gate_run.yaml")
    cfg = yaml.safe_load(cfg_path.read_text())
    subjects = tuple(int(s) for s in cfg.get("subjects", paths.gate_subjects))
    last = reconstruction_table_path(paths)
    for subj in subjects:
        last = aggregate_subject(subj, paths=paths, gate_run=cfg_path)
    return last


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m mirage_ablation.track_a.metrics_aggregate",
        description="Build reconstruction_table.csv from MIRAGE tables/*.tsv",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("configs/track_a/gate_run.yaml"),
    )
    parser.add_argument(
        "--subject",
        type=int,
        action="append",
        dest="subjects",
        help="Gate subject id (repeat for multiple; default all in gate_run.yaml)",
    )
    args = parser.parse_args(argv)
    paths = load_track_a_paths()
    if args.subjects:
        try:
            for subj in args.subjects:
                out = aggregate_subject(subj, paths=paths, gate_run=args.config)
        except (FileNotFoundError, ValueError) as exc:
            print(f"FAIL: {exc}", file=sys.stderr)
            return 1
    else:
        try:
            out = aggregate_all_subjects(paths=paths, gate_run=args.config)
        except (FileNotFoundError, ValueError) as exc:
            print(f"FAIL: {exc}", file=sys.stderr)
            return 1
    print(f"Wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())