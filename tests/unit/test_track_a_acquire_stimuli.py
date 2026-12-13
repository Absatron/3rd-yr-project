"""HF acquire for Track A imagery_stimuli_18.pt."""

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from mirage_ablation.track_a.acquire_stimuli import (
    copy_stimuli_into_dir,
    download_umn_imagery_stimuli,
    ensure_imagery_stimuli_from_hf,
    sha256_file,
    staging_root_for_nsd_imagery_hf,
)


def test_sha256_file_roundtrip(tmp_path: Path):
    payload = b"mirror gate stimulus tensor"
    f = tmp_path / "imagery_stimuli_18.pt"
    f.write_bytes(payload)
    assert len(sha256_file(f)) == 64


def test_download_umn_imagery_stimuli_mock_hf(tmp_path: Path):
    staging = tmp_path / "nsd_imagery_hf"
    staging.mkdir()

    def fake_download(**kwargs):
        local_dir = Path(kwargs["local_dir"])
        rel = kwargs["filename"]
        dest = local_dir / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(b"pt-bytes")
        return str(dest)

    report = download_umn_imagery_stimuli(
        staging,
        revision="abc123",
        hf_hub_download_fn=fake_download,
    )
    assert report.ok
    assert "imagery_stimuli_18.pt" in report.downloaded
    assert report.sha256["imagery_stimuli_18.pt"] == sha256_file(
        staging / "nsddata_stimuli/stimuli/imagery_stimuli_18.pt"
    )


def test_copy_stimuli_into_dir(tmp_path: Path):
    staging = tmp_path / "stage"
    rel = staging / "nsddata_stimuli/stimuli/imagery_stimuli_18.pt"
    rel.parent.mkdir(parents=True)
    rel.write_bytes(b"x")
    dest = tmp_path / "mirage/nsddata_stimuli/stimuli"
    notes = copy_stimuli_into_dir(staging, dest, basenames=("imagery_stimuli_18.pt",))
    assert (dest / "imagery_stimuli_18.pt").is_file()
    assert "copied_hf_staging" in notes["imagery_stimuli_18.pt"]


def test_ensure_imagery_stimuli_skips_when_present(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    stimuli_dir = tmp_path / "stimuli"
    stimuli_dir.mkdir()
    (stimuli_dir / "imagery_stimuli_18.pt").write_bytes(b"done")
    (stimuli_dir / "nsdimagery_stimuli.pkl3").write_bytes(b"done")

    called = MagicMock()

    def boom(*_a, **_k):
        called()
        raise AssertionError("should not download")

    monkeypatch.setattr(
        "mirage_ablation.track_a.acquire_stimuli.download_umn_imagery_stimuli",
        boom,
    )
    report, copied = ensure_imagery_stimuli_from_hf(stimuli_dir)
    assert not called.called
    assert copied == {}


def test_staging_root_default_under_data_root(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    monkeypatch.setenv("MIRAGE_ABLATION_DATA_ROOT", str(tmp_path))
    assert staging_root_for_nsd_imagery_hf() == tmp_path / "raw/nsd_imagery_hf"