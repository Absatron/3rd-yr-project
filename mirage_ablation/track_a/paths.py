"""Resolve configs/track_a/paths.yaml for laptop and CSF.

Examples:
    >>> from mirage_ablation.track_a.paths import load_track_a_paths
    >>> p = load_track_a_paths(scratch_root="/tmp/scratch-a", home_repo="/tmp/repo-a")
    >>> p.stimulus_assets["repo_id"]
    'reesekneeland/umn-imagery'
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from mirage_ablation.config.paths import repo_root

_TEMPLATE = re.compile(r"\{([a-z_]+)\}")


@dataclass(frozen=True)
class TrackAPaths:
    schema_version: str
    scratch_root: Path
    home_repo: Path
    processed_root: Path
    mirage_notebook_data_path: Path
    reproduction_gate_root: Path
    repo_relative_gate_root: Path
    mirage_src: Path
    stable_cascade: Path
    track_a_env: Path
    gate_subjects: tuple[int, ...]
    manifest_hashes: dict[str, str]
    stimulus_assets: dict[str, str]

    def resolve(self, key: str) -> Path:
        return getattr(self, key)  # type: ignore[no-any-return]


def _expand_mapping(text: str, mapping: dict[str, str]) -> str:
    def repl(match: re.Match[str]) -> str:
        name = match.group(1)
        if name not in mapping:
            raise KeyError(f"unknown paths.yaml placeholder {{{name}}}")
        return mapping[name]

    return _TEMPLATE.sub(repl, text)


def _expand_tree(node: Any, mapping: dict[str, str]) -> Any:
    if isinstance(node, str):
        return _expand_mapping(node, mapping)
    if isinstance(node, dict):
        return {k: _expand_tree(v, mapping) for k, v in node.items()}
    if isinstance(node, list):
        return [_expand_tree(v, mapping) for v in node]
    return node


def load_track_a_paths(
    config_path: Path | None = None,
    *,
    scratch_root: str | Path | None = None,
    home_repo: str | Path | None = None,
) -> TrackAPaths:
    cfg_file = config_path or (repo_root() / "configs" / "track_a" / "paths.yaml")
    raw = yaml.safe_load(cfg_file.read_text())
    csf = raw.get("csf", {})
    scratch = Path(
        scratch_root
        or os.environ.get("MIRAGE_ABLATION_SCRATCH_ROOT")
        or csf.get("scratch_root", "")
        or (Path.home() / "scratch/comp30030-mirage-ablation")
    )
    home = Path(
        home_repo
        or os.environ.get("MIRAGE_ABLATION_HOME_REPO")
        or csf.get("home_repo", "")
        or repo_root()
    )
    mapping = {
        "scratch_root": str(scratch),
        "home_repo": str(home),
    }
    expanded = _expand_tree(raw, mapping)
    gate_scope = expanded.get("gate_scope", {})
    subjects = tuple(int(s) for s in gate_scope.get("subjects", [1, 2, 5, 7]))
    return TrackAPaths(
        schema_version=str(expanded.get("schema_version", "")),
        scratch_root=scratch,
        home_repo=home,
        processed_root=Path(expanded["data"]["processed_root"]),
        mirage_notebook_data_path=Path(expanded["mirage_notebook_data_path"]),
        reproduction_gate_root=Path(expanded["artifacts"]["reproduction_gate_root"]),
        repo_relative_gate_root=Path(
            expanded["artifacts"]["repo_relative_gate_root"]
        ),
        mirage_src=Path(expanded["third_party"]["mirage_src"]),
        stable_cascade=Path(expanded["third_party"]["stable_cascade"]),
        track_a_env=Path(expanded["environment"]["track_a_env"]),
        gate_subjects=subjects,
        manifest_hashes=dict(expanded.get("manifest_hashes", {})),
        stimulus_assets=dict(expanded.get("stimulus_assets", {})),
    )