"""Track A S12 reproduction gate (TA.5) — compare metrics to MIRAGE Table 1."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import yaml


@dataclass(frozen=True)
class MetricSpec:
    key: str
    label: str
    reference: float
    tolerance: float
    column_candidates: tuple[str, ...]
    scale: str = "unit"


@dataclass
class SubjectMetricResult:
    subject_id: int
    metric: str
    value: float | None
    reference: float
    delta: float | None
    pass_: bool


def _load_reference(config_path: Path) -> tuple[dict, dict[str, MetricSpec]]:
    raw = yaml.safe_load(config_path.read_text())
    tol = float(raw.get("tolerance_absolute", 0.05))
    specs: dict[str, MetricSpec] = {}
    for key, body in raw.get("metrics", {}).items():
        specs[key] = MetricSpec(
            key=key,
            label=str(body.get("label", key)),
            reference=float(body["reference"]),
            tolerance=tol,
            column_candidates=tuple(body.get("column_candidates", [key])),
            scale=str(body.get("scale", "unit")),
        )
    return raw, specs


def _normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out.columns = [str(c).strip().lower().replace(" ", "_") for c in out.columns]
    return out


def _pick_column(df: pd.DataFrame, candidates: tuple[str, ...]) -> str | None:
    lowered = {c.lower(): c for c in df.columns}
    for cand in candidates:
        key = cand.lower().replace(" ", "_")
        if key in lowered:
            return lowered[key]
    return None


def _parse_subject(value: object) -> int | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    if isinstance(value, (int, np.integer)):
        return int(value)
    if isinstance(value, float):
        as_int = int(value)
        if abs(value - as_int) < 1e-9:
            return as_int
    text = str(value).strip().lower().replace("subj", "")
    if not text:
        return None
    try:
        return int(float(text))
    except ValueError:
        return None


def _scale_value(value: float, spec: MetricSpec) -> float:
    if spec.scale == "percent" and value <= 1.0:
        return value * 100.0
    return value


def evaluate_table(
    table_path: Path,
    reference_config: Path,
    *,
    min_subjects: int = 3,
) -> tuple[dict, int]:
    _, specs = _load_reference(reference_config)
    df = _normalize_columns(pd.read_csv(table_path, sep=None, engine="python"))
    subj_col = _pick_column(df, ("subject", "subj", "subject_id"))
    if subj_col is None:
        raise ValueError("reconstruction_table missing subject column")

    per_subject: list[SubjectMetricResult] = []
    metric_summary: dict[str, dict[str, object]] = {}

    for spec in specs.values():
        col = _pick_column(df, spec.column_candidates)
        if col is None:
            metric_summary[spec.key] = {
                "status": "FAIL",
                "reason": f"column not found among {spec.column_candidates}",
            }
            continue
        passes = 0
        rows: list[dict[str, object]] = []
        for _, row in df.iterrows():
            subj = _parse_subject(row[subj_col])
            if subj is None:
                continue
            raw_val = row[col]
            if pd.isna(raw_val):
                value = None
            else:
                value = _scale_value(float(raw_val), spec)
            if value is None:
                ok = False
                delta = None
            else:
                delta = abs(value - spec.reference)
                ok = delta <= spec.tolerance
            if ok:
                passes += 1
            per_subject.append(
                SubjectMetricResult(
                    subject_id=subj,
                    metric=spec.key,
                    value=value,
                    reference=spec.reference,
                    delta=delta,
                    pass_=ok,
                )
            )
            rows.append(
                {
                    "subject_id": subj,
                    "value": value,
                    "reference": spec.reference,
                    "delta": delta,
                    "pass": ok,
                }
            )
        status = "PASS" if passes >= min_subjects else "FAIL"
        metric_summary[spec.key] = {
            "status": status,
            "label": spec.label,
            "reference": spec.reference,
            "tolerance_absolute": spec.tolerance,
            "subjects_pass": passes,
            "min_subjects_required": min_subjects,
            "per_subject": rows,
        }

    overall = (
        "PASS"
        if metric_summary
        and all(m.get("status") == "PASS" for m in metric_summary.values())
        else "FAIL"
    )
    report = {
        "track": "A",
        "overall": overall,
        "input_table": str(table_path.resolve()),
        "reference_config": str(reference_config.resolve()),
        "metrics": metric_summary,
    }
    exit_code = 0 if overall == "PASS" else 1
    return report, exit_code


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m evaluation.reproduction_gate")
    parser.add_argument("--track", choices=["A"], default="A")
    parser.add_argument(
        "--input",
        type=Path,
        required=True,
        help="Directory or CSV path (expects metrics/reconstruction_table.csv if directory)",
    )
    parser.add_argument(
        "--reference",
        type=Path,
        default=Path("configs/track_a/gate_reference.yaml"),
    )
    parser.add_argument("--output", type=Path, help="gate_report.json path")
    args = parser.parse_args(argv)

    table = args.input
    if table.is_dir():
        table = table / "reconstruction_table.csv"
    if not table.is_file():
        print(f"FAIL: metrics table not found: {table}", file=sys.stderr)
        return 1

    ref = args.reference
    if not ref.is_file():
        print(f"FAIL: reference config missing: {ref}", file=sys.stderr)
        return 1

    raw_ref, _ = _load_reference(ref)
    min_subjects = int(raw_ref.get("min_subjects_pass_per_metric", 3))
    report, exit_code = evaluate_table(table, ref, min_subjects=min_subjects)

    out = args.output
    if out is None:
        if args.input.is_dir():
            out = args.input.parent / "gate_report.json"
        else:
            out = table.parent / "gate_report.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + "\n")
    print(f"Wrote {out} overall={report['overall']}")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())