"""Acquire MIRAGE notebook stimulus files from Hugging Face ``reesekneeland/umn-imagery``."""

from __future__ import annotations

import shutil
from dataclasses import dataclass, field
from hashlib import sha256
from pathlib import Path
from typing import Protocol

from mirage_ablation.config.paths import data_root

DEFAULT_UMN_IMAGERY_REPO_ID = "reesekneeland/umn-imagery"
DEFAULT_UMN_IMAGERY_REPO_TYPE = "dataset"

STIMULUS_HF_REL_PATHS: tuple[str, ...] = (
    "nsddata_stimuli/stimuli/imagery_stimuli_18.pt",
    "nsddata_stimuli/stimuli/nsdimagery_stimuli.pkl3",
)

TRACK_A_STIMULUS_ALLOW_PATTERNS: tuple[str, ...] = STIMULUS_HF_REL_PATHS


class HfHubDownload(Protocol):
    def __call__(
        self,
        *,
        repo_id: str,
        filename: str,
        repo_type: str,
        revision: str | None,
        local_dir: str,
        local_dir_use_symlinks: bool,
    ) -> str: ...


@dataclass
class StimuliAcquireReport:
    repo_id: str
    revision: str
    staging_root: Path
    downloaded: dict[str, Path] = field(default_factory=dict)
    sha256: dict[str, str] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def staging_root_for_nsd_imagery_hf() -> Path:
    """Scratch-relative HF staging tree (``data/raw/nsd_imagery_hf/``)."""
    return data_root() / "raw" / "nsd_imagery_hf"


def sha256_file(path: Path, *, chunk_size: int = 1 << 20) -> str:
    digest = sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def resolve_hf_revision(
    revision: str | None,
    *,
    repo_id: str = DEFAULT_UMN_IMAGERY_REPO_ID,
    repo_type: str = DEFAULT_UMN_IMAGERY_REPO_TYPE,
) -> str:
    """Return pinned revision or resolve ``main`` to the current dataset commit sha."""
    if revision and revision not in ("main", "master"):
        return revision
    from huggingface_hub import HfApi

    info = HfApi().repo_info(repo_id, repo_type=repo_type)
    sha = getattr(info, "sha", None) or ""
    return sha or (revision or "main")


def download_umn_imagery_stimuli(
    staging_root: Path | None = None,
    *,
    repo_id: str = DEFAULT_UMN_IMAGERY_REPO_ID,
    repo_type: str = DEFAULT_UMN_IMAGERY_REPO_TYPE,
    revision: str | None = None,
    only_filenames: tuple[str, ...] | None = None,
    hf_hub_download_fn: HfHubDownload | None = None,
) -> StimuliAcquireReport:
    """Download published stimulus files into the HF layout under ``staging_root``."""
    root = staging_root or staging_root_for_nsd_imagery_hf()
    root.mkdir(parents=True, exist_ok=True)
    resolved_revision = resolve_hf_revision(revision, repo_id=repo_id, repo_type=repo_type)
    report = StimuliAcquireReport(
        repo_id=repo_id, revision=resolved_revision, staging_root=root
    )

    download = hf_hub_download_fn
    if download is None:
        from huggingface_hub import hf_hub_download as download  # type: ignore[assignment]

    rel_paths = only_filenames or STIMULUS_HF_REL_PATHS
    for rel in rel_paths:
        try:
            returned = download(
                repo_id=repo_id,
                filename=rel,
                repo_type=repo_type,
                revision=revision,
                local_dir=str(root),
                local_dir_use_symlinks=False,
            )
            local_path = Path(returned)
            if not local_path.is_file():
                local_path = root / rel
            if not local_path.is_file():
                report.errors.append(f"hf download did not materialise file: {rel}")
                continue
            basename = Path(rel).name
            report.downloaded[basename] = local_path
            report.sha256[basename] = sha256_file(local_path)
        except OSError as exc:
            report.errors.append(f"hf download failed for {rel}: {exc}")
    return report


def copy_stimuli_into_dir(
    staging_root: Path,
    dest_dir: Path,
    *,
    basenames: tuple[str, ...] = ("imagery_stimuli_18.pt", "nsdimagery_stimuli.pkl3"),
) -> dict[str, str]:
    """Copy stimulus files from HF staging tree into ``dest_dir`` (mirage_dataset layout)."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    acquired: dict[str, str] = {}
    for name in basenames:
        src = staging_root / "nsddata_stimuli" / "stimuli" / name
        if not src.is_file():
            continue
        dest = dest_dir / name
        if dest.is_file():
            acquired[name] = f"present:{dest}"
            continue
        shutil.copy2(src, dest)
        acquired[name] = f"copied_hf_staging:{src}"
    return acquired


def ensure_imagery_stimuli_from_hf(
    stimuli_dir: Path,
    *,
    repo_id: str = DEFAULT_UMN_IMAGERY_REPO_ID,
    revision: str | None = None,
    expected_imagery_pt_sha256: str | None = None,
    hf_hub_download_fn: HfHubDownload | None = None,
) -> tuple[StimuliAcquireReport, dict[str, str]]:
    """Download (if needed) and copy HF stimuli into ``stimuli_dir``; verify ``.pt`` hash when set."""
    need_pt = not (stimuli_dir / "imagery_stimuli_18.pt").is_file()
    need_pkl3 = not (stimuli_dir / "nsdimagery_stimuli.pkl3").is_file()
    staging = staging_root_for_nsd_imagery_hf()
    only: list[str] = []
    if need_pt:
        only.append(STIMULUS_HF_REL_PATHS[0])
    if need_pkl3:
        only.append(STIMULUS_HF_REL_PATHS[1])
    if not only:
        report = StimuliAcquireReport(
            repo_id=repo_id, revision=revision or "main", staging_root=staging
        )
        return report, {}

    hf_report = download_umn_imagery_stimuli(
        staging,
        repo_id=repo_id,
        revision=revision,
        only_filenames=tuple(only),
        hf_hub_download_fn=hf_hub_download_fn,
    )
    copied = copy_stimuli_into_dir(staging, stimuli_dir)

    if expected_imagery_pt_sha256:
        pt_path = stimuli_dir / "imagery_stimuli_18.pt"
        if pt_path.is_file():
            actual = sha256_file(pt_path)
            if actual != expected_imagery_pt_sha256.lower():
                hf_report.errors.append(
                    "imagery_stimuli_18.pt sha256 mismatch vs configs/track_a/paths.yaml "
                    f"(expected {expected_imagery_pt_sha256}, got {actual})"
                )
    return hf_report, copied