"""Pinned third_party paths for MIRAGE S3 embedders (T-030)."""

from __future__ import annotations

import subprocess
from pathlib import Path

from mirage_ablation.config.paths import repo_root


def mirage_src_dir() -> Path:
    return repo_root() / "third_party" / "MIRAGE" / "src"


def stable_cascade_dir() -> Path:
    return repo_root() / "third_party" / "StableCascade"


def submodule_commit(path: Path) -> str | None:
    try:
        out = subprocess.check_output(
            ["git", "-C", str(path), "rev-parse", "HEAD"],
            stderr=subprocess.DEVNULL,
            text=True,
        )
        return out.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None


def mirage_fork_commit() -> str | None:
    return submodule_commit(repo_root() / "third_party" / "MIRAGE")


def stablecascade_commit() -> str | None:
    return submodule_commit(repo_root() / "third_party" / "StableCascade")


def ensure_stable_cascade_symlink() -> None:
    """MIRAGE expects ``src/StableCascade``; link to pinned ``third_party/StableCascade``."""
    link = mirage_src_dir() / "StableCascade"
    target = stable_cascade_dir()
    if not target.is_dir():
        raise FileNotFoundError(f"StableCascade submodule missing at {target}")
    if link.is_symlink():
        if link.resolve() == target.resolve():
            return
        link.unlink()
    elif link.exists():
        raise FileExistsError(f"{link} exists and is not the expected symlink")
    link.symlink_to(target, target_is_directory=True)