"""Synthetic NSD-like fixtures (generated at test time; no binary blobs in git)."""

from __future__ import annotations

from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import h5py
import nibabel as nib
import numpy as np
import pytest
from scipy.io import savemat

from mirage_ablation.config.schema import NsdImageryTestManifest


@pytest.fixture
def release_imagery_design():
    """Write release-shaped matrices and cue metadata into the supplied directory."""
    manifest_path = Path(__file__).resolve().parents[1] / "manifests/nsd_imagery_test_manifest_v1.json"
    manifest = NsdImageryTestManifest.model_validate_json(manifest_path.read_text())
    by_set = {
        stim_set: sorted((s.letter_cue, s.target_label) for s in manifest.imagery_stimuli if s.type == kind)
        for stim_set, kind in zip("ABC", ("simple", "complex", "conceptual"))
    }

    def write(directory: Path) -> None:
        cells = np.empty((1, 12), dtype=object)
        # The release repeats the A/B/C vision, attention, imagery first-pass
        # blocks before the three second-pass imagery blocks.
        specs = (
            ("visA", "A", 0), ("attA", "A", 6), ("imgA_1", "A", 18),
            ("visB", "B", 0), ("attB", "B", 6), ("imgB_1", "B", 24),
            ("visC", "C", 0), ("attC", "C", 6), ("imgC_1", "C", 30),
            ("imgA_2", "A", 18), ("imgB_2", "B", 24), ("imgC_2", "C", 30),
        )
        for i, (label, stim_set, glm_start) in enumerate(specs):
            cues = [cue for cue, _ in by_set[stim_set]]
            if label.startswith("att"):
                dm = np.zeros((480, 18), dtype=np.uint8)
                conditions = [(cue, response) for response in ("1", "0", "NaN") for cue in cues]
            elif label.startswith("vis"):
                dm = np.zeros((240, 12), dtype=np.uint8)
                conditions = [(cue, response) for response in ("1", "0") for cue in cues]
            else:
                dm = np.zeros((240, 6), dtype=np.uint8)
                conditions = cues
            glm = np.zeros((dm.shape[0], 36), dtype=np.uint8)
            for trial, col in enumerate([2, 5, 1, 4, 0, 3] * 8):
                if label.startswith("att"):
                    tr = 16 + 8 * trial
                    dm[tr : tr + 3, 12 + col] = dm[tr + 3 : tr + 6, col] = 1
                    glm[tr, glm_start + col] = glm[tr + 3, glm_start + 6 + col] = 1
                else:
                    tr = 12 + 4 * trial
                    response_offset = 6 * (trial % 2) if label.startswith("vis") else 0
                    dm[tr : tr + 3, col + response_offset] = 1
                    glm[tr, glm_start + col] = 1
            savemat(directory / f"{label}_dm.mat", {"dm": dm, "condit_list": np.array(conditions, dtype=object)})
            cells[0, i] = glm
        savemat(directory / "designmatrixGLMsingle.mat", {"stimulus": cells})

        cue_rows = [("stim_set", "target", "cue")]
        for stim_set, pairs in by_set.items():
            contents = [(i, target, cue) for i, (cue, target) in enumerate(pairs, start=1)]
            savemat(directory / f"{stim_set}_pair_list.mat", {"pair_list": np.array(contents, dtype=object)})
            cue_rows.extend((stim_set, target, cue) for _, target, cue in contents)
        # Minimal released workbook layout: the reader expects shared strings.
        ns = {"xmlns": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
        strings = ET.Element("sst", ns)
        sheet = ET.Element("worksheet", ns)
        data = ET.SubElement(sheet, "sheetData")
        for offset, values in enumerate(cue_rows):
            row = ET.SubElement(data, "row")
            for col, value in enumerate(values):
                ET.SubElement(ET.SubElement(strings, "si"), "t").text = value
                ET.SubElement(ET.SubElement(row, "c", {"t": "s"}), "v").text = str(3 * offset + col)
        with ZipFile(directory / "cue_pair_list.xlsx", "w") as archive:
            archive.writestr("xl/sharedStrings.xml", ET.tostring(strings))
            archive.writestr("xl/worksheets/sheet1.xml", ET.tostring(sheet))

    return write


@pytest.fixture
def repo_layout(tmp_path, monkeypatch):
    """Minimal repo + data roots for path/provenance tests."""
    monkeypatch.setenv("MIRAGE_ABLATION_REPO", str(tmp_path))
    monkeypatch.setenv("MIRAGE_ABLATION_DATA_ROOT", str(tmp_path / "data"))
    (tmp_path / "manifests").mkdir(parents=True)
    (tmp_path / "runs").mkdir(parents=True)
    return tmp_path


@pytest.fixture
def synthetic_volume(tmp_path):
    """4×5×6 float32 volume for NIfTI/HDF5 parity tests."""
    vol = np.arange(4 * 5 * 6, dtype=np.float32).reshape(4, 5, 6)
    return vol


@pytest.fixture
def synthetic_nsdgeneral_nii(tmp_path, synthetic_volume):
    """nsdgeneral mask with values {-1, 0, 1}."""
    data = np.zeros((4, 5, 6), dtype=np.float32)
    data[0, 0, 0] = -1.0
    data[1, 1, 1] = 1.0
    data[2, 2, 2] = 1.0
    path = tmp_path / "nsdgeneral.nii.gz"
    img = nib.Nifti1Image(data, np.eye(4))
    nib.save(img, path)
    return path


@pytest.fixture
def synthetic_session_h5(tmp_path, synthetic_volume):
    """Two sessions × 10 trials float32 betas (trial, x, y, z), percent signal change scale."""
    path = tmp_path / "betas_session01.hdf5"
    trials = 10
    stack = np.tile(synthetic_volume[np.newaxis, ...], (trials, 1, 1, 1)).astype(np.float32)
    with h5py.File(path, "w") as f:
        f.create_dataset("betas", data=stack, chunks=(1, 4, 5, 6))
    return path


@pytest.fixture
def synthetic_stim_csv(tmp_path):
    path = tmp_path / "nsd_stim_info_merged.csv"
    path.write_text(
        "cocoId,nsdId,shared1000,subject1_rep0,subject1_rep1,subject1_rep2\n"
        "1001,10,False,1,2,99999\n"
        "2002,20,True,0,0,0\n"
    )
    return path


@pytest.fixture
def synthetic_responses_tsv(tmp_path):
    path = tmp_path / "responses.tsv"
    path.write_text(
        "SUBJECT\tSESSION\tRUN\tTRIAL\t73KID\t10KID\n"
        "1\t1\t1\t1\t11\t1\n"
        "1\t1\t1\t2\t12\t2\n"
    )
    return path


@pytest.fixture
def synthetic_expdesign_mat(tmp_path):
    path = tmp_path / "nsd_expdesign.mat"
    savemat(path, {"masterordering": np.array([[1, 2]], dtype=np.float64)})
    return path


@pytest.fixture
def synthetic_mat_v73(tmp_path):
    """MATLAB v7.3-style HDF5 .mat (scipy.io.loadmat cannot read)."""
    path = tmp_path / "design_v73.mat"
    with h5py.File(path, "w") as f:
        f.create_dataset("dummy", data=np.array([1.0, 2.0]))
    return path


@pytest.fixture
def synthetic_nii_betas(tmp_path, synthetic_volume):
    """4D NIfTI (x, y, z, t) matching synthetic_session_h5 trial order."""
    trials = 10
    stack = np.tile(synthetic_volume[..., np.newaxis], (1, 1, 1, trials))
    path = tmp_path / "betas_session01.nii.gz"
    img = nib.Nifti1Image(stack.astype(np.float32), np.eye(4))
    nib.save(img, path)
    return path
