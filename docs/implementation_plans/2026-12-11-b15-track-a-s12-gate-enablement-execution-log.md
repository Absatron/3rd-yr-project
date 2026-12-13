# Execution Log: B15 Track A S12 gate enablement

**Date started:** 2026-12-11  
**Date completed (implementation slice):** 2026-12-11 @ IQG **PASS** (re-run; T-B15-7) — [PIR](../../post_implementation_reviews/2026-12-11-perception-imagery-latent-ablation-b15-track-a-s12-gate-enablement-review.md)  
**Operations still open:** CSF materialise + preflight **PASS**; full TA.2–TA.5 GPU chain (**M2** / **HG-2** not claimed)  
**Document version:** v1.1 (documentation reconciliation 2026-12-11)  
**Authority:** Study execution log blocker **B15**; execution plan Track A TA.2–TA.5  
**Executor:** execute-implementation-plan (AI-assisted)

## Slice boundary

| Field | Value |
|-------|--------|
| `baseline_sha` | `b7746ab8aad64842e48f8a22915ebf0c8bfe34d7` |
| `end_sha` | (uncommitted laptop slice) |
| `checkpoint_commit` | waived — awaiting investigator commit/push |
| `files_touched` | T-B15-1..7 slice + `mirage_ablation/track_a/{acquire_stimuli,materialise,metrics_aggregate}.py`, `cli.py`, `paths.py`, `configs/track_a/paths.yaml`, `scripts/{track_a_papermill.py,track_a_gate.sh}`, `scripts/csf/track_a_gate.sbatch`, `tests/unit/test_track_a_{acquire_stimuli,metrics_aggregate,paths}.py`, living docs |

## Pre-Execution Review

- No separate `docs/implementation_plans/*b15*plan.md` file; scope taken from study log **B15** row + user execution brief (TA.2–TA.5 enablement).
- **Prerequisite:** S1–S4 Setting A on scratch (HG-1) — confirmed in registry.
- **Pre-slice stimulus note (superseded @ T-B15-6):** At brief time, `imagery_stimuli_18.pt` was not listed on MIRAGE-root HF selective manifests. **Authoritative path:** `configs/track_a/paths.yaml` → `stimulus_assets` (`reesekneeland/umn-imagery` @ `d4db192b…`, sha pin) via `acquire_stimuli` / `hf_selective_download --profiles track_a_stimuli`; fallback `--external-stimuli-root` or NSD-Imagery sync — do not fabricate.

## Task Execution Record

### T-B15-1 — `mirage_dataset` materialisation CLI

- **Status:** PASS (code); CSF run **PENDING** git push
- **Artifacts:** `mirage_ablation/track_a/{materialise,preflight,paths,stimulus_pkl3,cli}.py`
- **Mapping documented:**
  - `perception_z_setting_a.h5` → `betas_all_subjNN_fp32_renorm.hdf5` dataset `betas` (row order = global trial index / MIRAGE `load_nsd` scan index)
  - `imagery_z.h5` → `preprocessed_data/subjectN/nsd_imagery.pt` (720 rows = `RUN_BLOCK_SPECS` / T-011 trial order)
  - `nsdimagery_stimuli.pkl3` built from official `cue_pair_list.xlsx` + design mats via `build_imagery_trials(subj=1)` when absent
  - Symlinks: `nsddata` → `data/raw/nsd`; `coco_images_224_float16.hdf5` → frozen_weights/mindeyev2
- **Verification:** Laptop `python -m mirage_ablation.track_a materialise` not run (no scratch data on Mac)

### T-B15-2 — Gate driver + Slurm

- **Status:** PASS (scaffold)
- **Artifacts:** `scripts/track_a_gate.sh` (steps: verify-env, materialise, preflight, train, inference, eval, **aggregate-metrics**, gate); `scripts/track_a_papermill.py` (ephemeral notebook copy + papermill); `configs/track_a/gate_run.yaml`; `scripts/csf/track_a_{materialise,train,inference,eval,gate}.sbatch`
- **Note:** Papermill patches vendored notebook **copies** only (interactive config cell); source `track_a/*.ipynb` unchanged.

### T-B15-3 — `evaluation.reproduction_gate` (TA.5)

- **Status:** PASS
- **Artifacts:** `evaluation/reproduction_gate.py`, `configs/track_a/gate_reference.yaml` (PixCorr 0.104, SSIM 0.398, CLIP 57.46%, ±0.05, ≥3/4 subjects)
- **Verification:** `pytest tests/unit/test_reproduction_gate.py` **PASS**

### T-B15-4 — Verification

- **Status:** **PASS** (laptop @ IQG bundle); CSF materialise/preflight **deferred**
- **Laptop (initial @ T-B15-4):** **4 passed** — `test_track_a_paths`, `test_reproduction_gate`, `test_track_a_stimulus_pkl3`
- **Authoritative IQG bundle (T-B15-6/7 included):** `python3 -m pytest` from repo root on  
  `tests/unit/test_track_a_paths.py` `test_reproduction_gate.py` `test_track_a_stimulus_pkl3.py` `test_track_a_acquire_stimuli.py` `test_track_a_metrics_aggregate.py` → **13 passed** (IQG re-run 2026-12-11)
- **CSF:** `track_a_materialise.sbatch` + materialised-tree `preflight` **PASS** — **not run** (slice uncommitted @ gate time)

### T-B15-5 — Living docs

- **Status:** PASS (this log + registry/execution log/csf-environment/study log updates in same slice)

### T-B15-7 — TA.4 → TA.5 `reconstruction_table.csv` aggregation

- **Status:** PASS (code + laptop pytest)
- **Artifacts:** `mirage_ablation/track_a/metrics_aggregate.py`; `tests/unit/test_track_a_metrics_aggregate.py`; hooks in `scripts/track_a_papermill.py`, `scripts/track_a_gate.sh` (`aggregate-metrics`), `scripts/csf/track_a_gate.sbatch`
- **Behaviour:** Read MIRAGE eval TSV under `mirage_src/tables/` (configurable via `gate_run.yaml` `eval.tables_dir` / `tables_subdir`); model name from `train.model_name_template`; column means match `final_evaluations_multi_mi.ipynb` (drop `sample`/`repetition` then `.mean()`); upsert rows at `{reproduction_gate_root}/metrics/reconstruction_table.csv`
- **Verification:** `pytest tests/unit/test_track_a_metrics_aggregate.py tests/unit/test_reproduction_gate.py` → **6 passed**
- **IQG:** Initial B15 gate **FAIL** 4b High remediated in code; re-gate **PASS** 2026-12-11 (`docs/quality_gates/2026-12-11-b15-track-a-s12-gate-enablement-implementation-quality-gate-rerun.md`)

### T-B15-6 — HF acquire `imagery_stimuli_18.pt` (`reesekneeland/umn-imagery`)

- **Status:** PASS (code + laptop/CSF download); materialise→mirage_dataset **PENDING** git push + Slurm
- **Authority:** Investigator ad-hoc slice 2026-12-11 (hold commits)
- **Artifacts:**
  - `mirage_ablation/track_a/acquire_stimuli.py` — `hf_hub_download`, staging `data/raw/nsd_imagery_hf/`, sha256 verify vs `paths.yaml`
  - `mirage_ablation/track_a/materialise.py` — auto HF acquire when `.pt`/`.pkl3` missing (after external/raw copy)
  - `mirage_ablation/track_a/cli.py` — `acquire-stimuli`; `materialise --skip-hf-stimuli`
  - `configs/track_a/paths.yaml` → `stimulus_assets` (`repo_id`, `umn_imagery_revision`, `imagery_stimuli_18_sha256`)
  - `scripts/csf/hf_selective_download.py` — profile `track_a_stimuli`
  - `tests/unit/test_track_a_acquire_stimuli.py`
- **Pinned asset (HF @ `d4db192bcb00bf0425f519a44046905f7abb133f`):**
  - `imagery_stimuli_18.pt` sha256 **`1614439af504a23d9349c888a46b4ac0e32133c954baf71dd01cbb1be13c0773`**
  - `nsdimagery_stimuli.pkl3` sha256 `05f0248ff532a723072e89e2d4bf1dccd25c5ed65632b3d684edc85598617a47` (download only; pkl3 may still be built locally)
- **Verification:**
  - Laptop: `pytest tests/unit/test_track_a_acquire_stimuli.py tests/unit/test_track_a_paths.py tests/unit/test_reproduction_gate.py tests/unit/test_track_a_stimulus_pkl3.py` → **9 passed**
  - `pytest mirage_ablation/track_a/paths.py --doctest-modules` → **1 passed**
  - Laptop: `python -m mirage_ablation.track_a acquire-stimuli` → exit **0** (staging under Mac scratch)
  - CSF BatchMode (`login2.csf3`): track_a env `hf_hub_download` → `~/scratch/.../data/raw/nsd_imagery_hf/nsddata_stimuli/stimuli/imagery_stimuli_18.pt`; `sha256sum` matches pin **1614439a…**
- **CSF serial Slurm:** not submitted (login-node probe sufficient); post-push: `hf_selective_download.py --profiles track_a_stimuli` or materialise step

## Deviations register

| Change | Reason | Approved |
|--------|--------|----------|
| Ephemeral notebook JSON patch for papermill args | Vendored notebooks lack `# parameters` cell; notebook source frozen | B15 brief (paths/env only) |
| `papermill` added to `requirements-track-a.txt` | Driver dependency | TA.2–TA.5 plan |

## Open Issues

| Issue | Status |
|-------|--------|
| B15 IQG 4b — TA.4 `reconstruction_table.csv` | **PASS** @ IQG re-run 2026-12-11 (`…-implementation-quality-gate-rerun.md`) |
| `imagery_stimuli_18.pt` on `data/mirage_dataset` | **Open** — HF staging on scratch OK; materialise job after push |
| CSF materialise + preflight PASS | **Open** — needs commit/push + `sbatch track_a_materialise.sbatch` |
| Full TA.2–TA.5 GPU chain | **Out of slice** — route `execute-experiment` after IQG PASS + preflight PASS |

## Summary

- **Implementation slice:** **COMPLETE** @ IQG **PASS** 2026-12-11 — `docs/quality_gates/2026-12-11-b15-track-a-s12-gate-enablement-implementation-quality-gate-rerun.md` (initial FAIL remediated @ T-B15-7).
- **PIR:** [2026-12-11 B15 Track A S12 gate enablement](../../post_implementation_reviews/2026-12-11-perception-imagery-latent-ablation-b15-track-a-s12-gate-enablement-review.md) — acceptable with reconciliation.
- **Operational (not implementation incompleteness):** commit/push → CSF materialise + preflight **PASS** → **`execute-experiment`** full TA.2–TA.5 GPU chain → **M2** / **HG-2** (unchanged **blocked** until operational gate).

## Reconciliation Change Log

| Version | Date | Change | Classification | Source |
|---|---|---|---|---|
| v1.1 | 2026-12-11 | Close implementation @ IQG PASS; ops open items; HF pre-exec footnote; T-B15-4 → 13-test bundle | Correction / Clarification | [PIR 2026-12-11 B15](../../post_implementation_reviews/2026-12-11-perception-imagery-latent-ablation-b15-track-a-s12-gate-enablement-review.md) §8 |