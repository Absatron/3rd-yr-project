#!/usr/bin/env python3
"""Verify Track A conda env against configs/environments/track_a.lock (TA.1)."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

# pip freeze / lock line: pkg==version or "pkg @ VCSurl"
_FREEZE_EQ = re.compile(r"^([A-Za-z0-9_.-]+)==(.+)$")
_COMMENT_PIN = re.compile(r"^#\s*([A-Za-z0-9_.+-]+)==(.+)$")


def _norm_pkg(name: str) -> str:
    return name.strip().lower().replace("_", "-")


def parse_lock(text: str) -> tuple[str, list[tuple[str, str]]]:
    """
    Returns (mode, entries).

    mode:
      - ``frozen``: active pip-freeze lines (post-CSF freeze)
      - ``comment_pins``: only ``# pkg==ver`` scaffold pins (pre-freeze)
      - ``empty``: no verifiable pins
    entries: list of (normalized_pkg, spec) where spec is version or full freeze line tail
    """
    freeze_lines: list[str] = []
    comment_pins: list[tuple[str, str]] = []

    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#"):
            m = _COMMENT_PIN.match(line)
            if m:
                comment_pins.append((_norm_pkg(m.group(1)), m.group(2).strip()))
            continue
        freeze_lines.append(line)

    if freeze_lines:
        entries: list[tuple[str, str]] = []
        for line in freeze_lines:
            if " @ " in line:
                pkg_part, spec = line.split(" @ ", 1)
                entries.append((_norm_pkg(pkg_part), spec.strip()))
            else:
                m = _FREEZE_EQ.match(line)
                if m:
                    entries.append((_norm_pkg(m.group(1)), m.group(2).strip()))
                else:
                    entries.append((_norm_pkg(line.split("==")[0]), line))
        return "frozen", entries

    if comment_pins:
        return "comment_pins", comment_pins

    return "empty", []


def _pip_freeze_map() -> dict[str, str]:
    out = subprocess.check_output(
        [sys.executable, "-m", "pip", "freeze"],
        text=True,
    )
    mapping: dict[str, str] = {}
    for raw in out.splitlines():
        line = raw.strip()
        if not line:
            continue
        if " @ " in line:
            pkg_part, spec = line.split(" @ ", 1)
            mapping[_norm_pkg(pkg_part)] = spec.strip()
        else:
            m = _FREEZE_EQ.match(line)
            if m:
                mapping[_norm_pkg(m.group(1))] = m.group(2).strip()
    return mapping


def _pip_show_version(name: str) -> str:
    try:
        out = subprocess.check_output(
            [sys.executable, "-m", "pip", "show", name],
            text=True,
            stderr=subprocess.DEVNULL,
        )
    except subprocess.CalledProcessError:
        return ""
    for line in out.splitlines():
        if line.startswith("Version:"):
            return line.split(":", 1)[1].strip()
    return ""


def verify_lock(lock_path: Path) -> int:
    text = lock_path.read_text()
    mode, entries = parse_lock(text)

    if mode == "empty":
        print(
            "FAIL: track_a.lock has no verifiable pins "
            "(expected comment pins or post-freeze pip freeze lines)",
            file=sys.stderr,
        )
        return 1

    if mode == "comment_pins":
        print(
            "INFO: track_a.lock pre-freeze — checking scaffold comment pins only "
            "(run create_track_a_env.sbatch for full freeze)"
        )
        fail = False
        for pkg, want in sorted(entries, key=lambda x: x[0]):
            got = _pip_show_version(pkg)
            if not got:
                print(f"FAIL: package {pkg} not installed in track_a env")
                fail = True
                continue
            if got != want:
                print(f"FAIL: {pkg} want=={want} got=={got}")
                fail = True
            else:
                print(f"OK: {pkg}=={got}")
        return 1 if fail else 0

    # Post-freeze: every lock line must match pip freeze in this env
    print("INFO: track_a.lock post-freeze — enforcing full pip freeze parity")
    freeze_map = _pip_freeze_map()
    fail = False
    for pkg, want in sorted(entries, key=lambda x: x[0]):
        got = freeze_map.get(pkg)
        if got is None:
            print(f"FAIL: package {pkg} not installed (expected from lock)")
            fail = True
            continue
        if got != want:
            print(f"FAIL: {pkg} want=={want} got=={got}")
            fail = True
        else:
            print(f"OK: {pkg}=={got}")
    return 1 if fail else 0


def main() -> int:
    repo = Path(__file__).resolve().parent.parent
    lock = repo / "configs" / "environments" / "track_a.lock"
    if not lock.is_file():
        print(f"FAIL: missing {lock}", file=sys.stderr)
        return 1
    return verify_lock(lock)


if __name__ == "__main__":
    sys.exit(main())