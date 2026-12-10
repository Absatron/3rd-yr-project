#!/usr/bin/env python3
"""Preflight checks before training (manifest hashes, data layout)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[1]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from mirage_ablation.config.paths import raw_nsd_dir, raw_nsd_imagery_dir
from mirage_ablation.provenance import ManifestHashError, verify_manifest_hashes
from mirage_ablation.splits.leakage import (
    checklist_exit_code,
    default_checklist_path,
    format_table,
    run_checklist,
    write_checklist,
)


def _check_sidecar(json_name: str) -> list[str]:
    try:
        verify_manifest_hashes(
            check_registry=False,
            manifest_names=(json_name,),
        )
    except ManifestHashError as exc:
        return [str(exc)]
    return []


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--leakage-checklist",
        action="store_true",
        help="Run HG-1 leakage checklist (requires S4 outputs on scratch).",
    )
    parser.add_argument(
        "--setting",
        choices=["A", "a", "B", "b"],
        default="A",
        help="Split setting for checklist evidence paths (default A).",
    )
    args = parser.parse_args()

    issues: list[str] = []
    issues.extend(_check_sidecar("nsd_imagery_test_manifest_v1.json"))
    issues.extend(_check_sidecar("stimulus_overlap_audit.json"))

    cue = raw_nsd_imagery_dir() / "experiments" / "nsdimagery" / "cue_pair_list.xlsx"
    if not cue.is_file():
        issues.append(f"missing imagery metadata: {cue}")

    stim = raw_nsd_dir() / "experiments" / "nsd" / "nsd_stim_info_merged.csv"
    if not stim.is_file():
        issues.append(f"missing NSD stim info: {stim}")

    if args.leakage_checklist:
        if issues:
            for i in issues:
                print(f"FAIL: {i}", file=sys.stderr)
            return 1
        setting = args.setting.upper()
        items = run_checklist(setting=setting)
        out = default_checklist_path(setting)
        write_checklist(items, out)
        print(format_table(items))
        print(f"leakage_checklist.json → {out}")
        code = checklist_exit_code(items)
        if code != 0:
            print(
                f"leakage checklist exit {code} "
                f"(PASS={sum(1 for i in items if i.status=='PASS')}, "
                f"FAIL={sum(1 for i in items if i.status=='FAIL')}, "
                f"DEFERRED={sum(1 for i in items if i.status=='DEFERRED')})",
                file=sys.stderr,
            )
        return code

    if issues:
        for i in issues:
            print(f"FAIL: {i}", file=sys.stderr)
        return 1

    print("preflight: PASS (manifest files present; HG-0 sign-off still required before training)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
