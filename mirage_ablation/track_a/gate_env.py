"""Track A gate PYTHONPATH and env contract (B16)."""

from __future__ import annotations

import os
from pathlib import Path

from mirage_ablation.config.paths import repo_root
from mirage_ablation.track_a.paths import TrackAPaths, load_track_a_paths


def gate_pythonpath_entries(
    *,
    home_repo: Path | None = None,
    mirage_src: Path | None = None,
) -> list[str]:
    """Ordered PYTHONPATH roots: repo (mirage_ablation + evaluation), MIRAGE src."""
    paths = load_track_a_paths(
        home_repo=home_repo or repo_root(),
        scratch_root=os.environ.get("MIRAGE_ABLATION_SCRATCH_ROOT"),
    )
    repo = Path(home_repo or paths.home_repo).resolve()
    mirage = Path(mirage_src or paths.mirage_src).resolve()
    return [str(repo), str(mirage)]


def compose_pythonpath(
    extra: str | None = None,
    *,
    home_repo: Path | None = None,
    mirage_src: Path | None = None,
) -> str:
    """Build PYTHONPATH with gate entries first, then extra segments (deduped)."""
    segments: list[str] = []
    seen: set[str] = set()
    for part in gate_pythonpath_entries(home_repo=home_repo, mirage_src=mirage_src):
        if part not in seen:
            segments.append(part)
            seen.add(part)
    if extra:
        for part in extra.split(os.pathsep):
            part = part.strip()
            if part and part not in seen:
                segments.append(part)
                seen.add(part)
    return os.pathsep.join(segments)


def apply_gate_pythonpath(
    env: dict[str, str] | None = None,
    *,
    paths: TrackAPaths | None = None,
) -> dict[str, str]:
    """Return env with gate PYTHONPATH and standard MIRAGE_ABLATION_* defaults."""
    p = paths or load_track_a_paths()
    out = dict(env or os.environ)
    scratch = str(p.scratch_root)
    out.setdefault("MIRAGE_ABLATION_SCRATCH_ROOT", scratch)
    out.setdefault("MIRAGE_ABLATION_DATA_ROOT", str(p.scratch_root / "data"))
    out.setdefault("MIRAGE_ABLATION_HOME_REPO", str(p.home_repo))
    out.setdefault(
        "MIRAGE_ABLATION_RUNS_ROOT",
        os.environ.get("MIRAGE_ABLATION_RUNS_ROOT", str(p.scratch_root / "runs")),
    )
    out["PYTHONPATH"] = compose_pythonpath(
        out.get("PYTHONPATH"),
        home_repo=p.home_repo,
        mirage_src=p.mirage_src,
    )
    return out


def export_shell_snippet() -> str:
    """Lines suitable for scripts/track_a_gate_env.sh (document parity)."""
    return (
        '# PYTHONPATH: repo root + third_party/MIRAGE/src (see gate_env.py)\n'
        'export PYTHONPATH="${REPO_ROOT}/third_party/MIRAGE/src:${REPO_ROOT}${PYTHONPATH:+:${PYTHONPATH}}"\n'
    )