#!/usr/bin/env python3
"""Thin shim — prefer: python3 -m mirage_ablation.track_a.papermill_cli"""

from __future__ import annotations

from mirage_ablation.track_a.papermill_cli import main

if __name__ == "__main__":
    raise SystemExit(main())