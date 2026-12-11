# Execution Log: M1 Shared Ingest Foundation (S1–S4, Track B) — IP-1 Foundation

**Date started:** 2026-10-28
**Date completed:** In progress — **IP-1 CSF complete**; **T-004b PASS**; v3 probe PASS; **T-015 PASS** (26202382); **T-014 production S1 PASS** 8/8 (26268040 + 26268187 + **26269125_4**; git **0127fdf**)
**Implementation Plan:** `implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-implementation-plan.md`
**Executor:** AI-assisted (execute-implementation-plan)
**Milestone scope:** IP-1 only (T-001, T-002, T-003, T-004, T-005, T-050; T-004b scripts)

---

## Pre-Execution Review

### Issues Identified Before Starting
- CSF `ssh -o BatchMode=yes csf3` returned `Permission denied (keyboard-interactive)` — Duo/ControlMaster not active for agent session. CSF sbatch, behav sync, env create, probe, and CSF pytest deferred to investigator handoff.

### Prerequisites Confirmed
- [x] Plan status: Approved with D1/D3/D4 in `runs/registry.yaml`
- [x] Laptop Python 3.11.5 available
- [ ] CSF BatchMode SSH (BLOCKED — user must `ssh -Y csf3` and approve Duo)
- [x] Manifest sidecars present in repo

---

## Task Execution Record

### T-001: Track B environment and lock file
- **Status:** PARTIAL (CSF job running)
- **Started:** 2026-10-28
- **Completed:** 2026-10-28 (laptop); CSF env BLOCKED
- **Verification result:**
  - Laptop: `.venv-track-b` Python 3.11.5; `pip install -r requirements-track-b.txt` OK
  - `configs/environments/track_b.lock` from venv `pip freeze` (CPU stack; CSF GPU freeze pending `create_track_b_env.sbatch`)
  - `scripts/csf/create_track_b_env.sbatch` added
  - CSF conda env + import probe: **not run** (SSH blocked)
- **Acceptance criteria met:**
  - [ ] CSF env import probe in job
  - [x] Laptop Python 3.11.x
  - [x] Lock committed; registry `environment_pins.track_b_python` updated
  - [x] Laptop venv + `python3 -m pytest tests/unit -q` green (8 passed, 1 skipped)

### T-002: Pytest configuration and fixture builders
- **Status:** PASS
- **Verification result:** `python3 -m pytest tests/unit -q` → 8 passed, 1 skipped; `python3 -m pytest -m csf_data -q` → 1 skipped
- **Acceptance criteria met:**
  - [x] Unit suite passes including `test_manifest_schema.py`, `test_mirage_split.py`
  - [x] `csf_data` tests skip without `MIRAGE_ABLATION_DATA_ROOT`

### T-003: Shared infrastructure — paths, subjects, provenance, hash gate
- **Status:** PASS
- **Verification result:** `test_paths.py`, `test_provenance.py` green; `python3 scripts/preflight.py` → PASS (unchanged message)
- **Acceptance criteria met:**
  - [x] `make_run_id` patterns (date-prefixed)
  - [x] Hash gate sidecar + registry checks in `verify_manifest_hashes()`
  - [x] `RunRecord` pydantic model + `write_run_record`
  - [x] Preflight output unchanged on laptop

### T-004: Fetch behavioural responses
- **Status:** PASS
- **Verification result:** CSF 2026-10-28 — all eight `~/scratch/.../ppdata/subj{01..08}/behav/responses.tsv` present; sync not required.
- **Acceptance criteria met:**
  - [x] 8× `responses.tsv` on scratch
  - [x] Sync logged in `runs/execution_log.md`

### T-004b: v3 beta re-sync (optional parallel)
- **Status:** PASS (2026-12-09)
- **Verification result:** Arrays **26187311** (perception), **26187312** (imagery) — 8/8 tasks **COMPLETED** `0:0`. Acceptance on login node: perception session counts match expected; S3 dryrun 0 transfer lines all subjects; imagery `betas_nsdimagery.hdf5` 8/8 under `nsdimagerybetas_fithrf_GLMdenoise_RR`. Prior smoke **23913251** subj01.
- **Acceptance criteria met:**
  - [x] Session HDF5 counts / dryrun parity (all 8 perception + imagery)
  - [x] Job IDs in registry + execution log (full v3 batch)

### T-005: Data-format probe on CSF
- **Status:** PARTIAL
- **Verification result:** `mirage_ablation/ingest/probe.py`, `ingest/cli.py --probe`, `s1_probe.sbatch`; unit tests `test_probe.py` green on synthetic fixtures.
- **Acceptance criteria met (real data):**
  - [ ] `format_probe.json` on scratch with all T-005 criteria (requires CSF sbatch after T-001 CSF env + data)

### T-050: CSF pytest jobscript
- **Status:** PARTIAL
- **Verification result:** `scripts/csf/pytest_track_b.sbatch` added. **Not submitted** (SSH blocked).
- **Acceptance criteria met:**
  - [ ] Unit suite passes on CSF at same commit

---

## Milestone Record

| Milestone | Status | Date | Notes |
|---|---|---|---|
| IP-1 Foundation | **COMPLETE (CSF)** | 2026-10-28 | Env **23914135**; pytest **23914147**; probe **23915227** PASS |

---

## Amendment 2026-10-28 (CSF resume)

**Git:** `f995320` on CSF home (bootstrap fix pushed from laptop).

**Root cause (job 23912772):** `/opt/apps/etc/modulefiles/interpreters/miniforge/README` — shared `miniforge` withdrawn 2026-10-26; `module load miniforge` fails on login and serial nodes.

**Fix:** Installed Miniforge3 to `~/miniforge3`; Slurm scripts source `scripts/csf/csf_conda_bootstrap.sh`.

**Slurm (submit from scratch, dependency chain):**

| Job ID | Script | Notes |
|--------|--------|-------|
| 23913250 | `create_track_b_env.sbatch` | T-001 CSF env + freeze |
| 23913397 | `pytest_track_b.sbatch` | `afterok:23913250` |
| 23913398 | `s1_probe.sbatch` | `afterok:23913250`, `BETA_VERSION=betas_fithrf` |
| 23913251 | `sync_m1_perception_subj.sbatch` | Optional T-004b smoke subj01 v3 |

**Monitor:** `sacct -j 23913250,23913397,23913398,23913251 -X --format=JobID,JobName,State,ExitCode,Elapsed`

**After 23913250 COMPLETED:** If `configs/environments/track_b.lock` changed on CSF repo clone inside job, `git pull` on laptop and commit lock. Verify probe output under `$SCRATCH/runs/*/format_probe.json`.

---

## Amendment 2026-10-28 (env retry — job 23913250 FAILED)

**Git:** CSF home pulled **`af29202`** (CPU-only IP-1 env install; GPU stack gated by `INSTALL_GPU=1`).

**Root cause (23913250):** `pip install -r requirements-track-b-gpu.txt` used wrong git repo for `pytorch-tools` (`pidgy/…` vs MIRAGE `pabloppp/…`).

**Slurm actions (execute-implementation-plan CSF handoff):**

| Job ID | Script | State / notes |
|--------|--------|----------------|
| 23913250 | `create_track_b_env.sbatch` | **FAILED** 1:0 (~5:32) |
| 23913397 | `pytest_track_b.sbatch` | **CANCELLED** (orphaned `afterok:23913250`) |
| 23913398 | `s1_probe.sbatch` | **CANCELLED** (orphaned `afterok:23913250`) |
| **23914049** | `create_track_b_env.sbatch` | **RUNNING** — no `INSTALL_GPU` |
| 23913251 | `sync_m1_perception_subj.sbatch` | **RUNNING** — v3 smoke subj01 (note only) |

**Monitor:** `sacct -j 23914049,23913251 -X --format=JobID,JobName,State,ExitCode,Elapsed`

**Pending (after 23914049 COMPLETED):** Resubmit `pytest_track_b.sbatch` and `s1_probe.sbatch` with `BETA_VERSION=betas_fithrf`; **do not** use `afterok` unless chaining fresh job IDs. Log IDs in registry + this log.

**Handoff:** IP-2 **not** started.

---

## Amendment 2026-10-28 (pyarrow pin — job 23914049 FAILED → 23914089)

**Git:** CSF home pulled **`9383632`** (`pyarrow>=14,<18` in `requirements-track-b.txt`; force reinstall in `create_track_b_env.sbatch`).

**Root cause (23914049):** Import probe — `pyarrow` 26 incompatible with pinned `numpy<2` (needs NumPy 2.0). Job **FAILED** 1:0 (~1:20).

**Slurm actions:**

| Job ID | Script | State / notes |
|--------|--------|----------------|
| 23914049 | `create_track_b_env.sbatch` | **FAILED** 1:0 — pyarrow/numpy mismatch |
| **23914089** | `create_track_b_env.sbatch` | **FAILED** 1:0 (~1:30) — force-reinstall → numpy 2.x / h5py |

**Monitor:** `sacct -j 23914089,23913251 -X --format=JobID,JobName,State,ExitCode,Elapsed`

**Pending (after 23914089 COMPLETED):** Resubmit `pytest_track_b.sbatch` and `s1_probe.sbatch` with `BETA_VERSION=betas_fithrf`; no `afterok`. Log IDs in registry + this log.

**Handoff:** IP-2 **not** started.

---

## Amendment 2026-10-28 (force-reinstall — job 23914089 FAILED → 23914135)

**Git:** CSF home pulled **`9295b81`** (`pyarrow==17.0.0`; install `numpy>=1.23.2,<2` before `-r requirements-track-b.txt`; removed force-reinstall from `create_track_b_env.sbatch`).

**Root cause (23914089):** `pip install --force-reinstall pyarrow` after main requirements upgraded **numpy to 2.4.6**; import probe failed on **h5py** (`numpy.dtype size changed`).

**Slurm actions:**

| Job ID | Script | State / notes |
|--------|--------|----------------|
| 23914089 | `create_track_b_env.sbatch` | **FAILED** 1:0 (~1:30) — force-reinstall → numpy 2.x / h5py |
| **23914135** | `create_track_b_env.sbatch` | **RUNNING** at handoff — no `INSTALL_GPU` |

**Monitor:** `sacct -j 23914135,23913251 -X --format=JobID,JobName,State,ExitCode,Elapsed`

**Pending (after 23914135 COMPLETED):** Resubmit `pytest_track_b.sbatch` and `s1_probe.sbatch` with `BETA_VERSION=betas_fithrf`; no `afterok`. Log IDs in registry + this log.

**Handoff:** IP-2 **not** started.

---

## Deviations Register

| # | Task | What Changed | Reason | Approved By |
|---|---|---|---|---|
| 1 | T-001 | Replaced `module load miniforge` with `scripts/csf/csf_conda_bootstrap.sh` + user `~/miniforge3` install on CSF | CSF removed shared miniforge module 2026-10-26 (README on module path); job 23912772 failed | User handoff 2026-10-28 (fix env bootstrap) |
| 2 | T-010 / T-015 | `build_perception_trials` uses `SESSION,RUN,TRIAL` sort + per-session `cumcount` for `masterordering` index | NSD `responses.tsv` `TRIAL` is within `RUN`; duplicate `(SESSION,TRIAL)` without `RUN` broke reconciliation | Plan Source 3 cites `RUN`; fix 2026-12-09 execute-implementation-plan |

---

## Open Issues

| # | Issue | Status | Resolution |
|---|---|---|---|
| 1 | CSF BatchMode SSH unavailable | Resolved | BatchMode OK 2026-10-28 |
| 2 | `track_b.lock` CPU-only from laptop venv | Resolved | CSF freeze copied 2026-10-28 (`89b00ee…`) |
| 3 | Probe/sbatch fixes not on `origin/main` | Open | Commit `probe.py` + `s1_probe.sbatch` + lock; CSF `git pull`; re-enable `git pull` in sbatch |

---

## CSF handoff commands (after Duo login)

```bash
ssh -Y csf3
cd ~/comp30030-mirage-ablation && git pull
cd ~/scratch/comp30030-mirage-ablation && sbatch ~/comp30030-mirage-ablation/scripts/csf/create_track_b_env.sbatch
# after env job OK:
bash ~/comp30030-mirage-ablation/scripts/csf/sync_m1_behav.sh
cd ~/scratch/comp30030-mirage-ablation && sbatch ~/comp30030-mirage-ablation/scripts/csf/pytest_track_b.sbatch
sbatch --export=ALL,BETA_VERSION=betas_fithrf ~/comp30030-mirage-ablation/scripts/csf/s1_probe.sbatch
# optional T-004b smoke:
sbatch --export=SUBJ=01,BETA_VERSION=betas_fithrf_GLMdenoise_RR ~/comp30030-mirage-ablation/scripts/csf/sync_m1_perception_subj.sbatch
```

Monitor: `sacct -j <JOBID> --format=JobID,State,ExitCode,Elapsed,MaxRSS`

---

**Handoff:** IP-2 **not** started.

---

## Amendment 2026-10-28 (IP-1 CSF verification — execute-implementation-plan)

**CSF git:** `52829fa` (AGENTS.md polling rules only; code at `9295b81` until probe/sbatch commit).

**Jobs (sequential handoff after env COMPLETED):**

| Job ID | Script | State | Notes |
|--------|--------|-------|-------|
| 23914135 | `create_track_b_env.sbatch` | **COMPLETED** 0:0 (~1:06) | T-001 CSF env |
| 23914147 | `pytest_track_b.sbatch` | **COMPLETED** 0:0 (~0:10) | 8 passed, 1 skipped |
| 23914156 | `s1_probe.sbatch` (serial) | **OUT_OF_MEMORY** 0:125 | `_nifti_info` loaded full 4D NIfTI |
| 23914541 | `s1_probe.sbatch` (serial) | **OUT_OF_MEMORY** 0:125 | same |
| 23914911 | `s1_probe.sbatch` (serial) | **OUT_OF_MEMORY** 0:125 | same |
| 23915059 | `s1_probe.sbatch` (`multicore_small -n 4`) | **FAILED** 1:0 | RAM OK; axis int16 + design count logic |
| **23915227** | `s1_probe.sbatch` (`multicore_small -n 4`) | **COMPLETED** 0:0 (~4:01) | `format_probe.json` **validation_pass: true** |

**Fixes (laptop, uncommitted — push before next CSF `git pull` in sbatch):**

- `mirage_ablation/ingest/probe.py`: skip 4D NIfTI full load (R13); int16 HDF5/NIfTI axis parity; design trial count = Σ `(dm rows × cols) // 60` over 12 `*_dm.mat` (720 = imagery betas rows).
- `scripts/csf/s1_probe.sbatch`: `-p multicore_small -n 4` (serial ~5 GB OOM on axis probe).

**Artifacts:** `runs/format_probe_subj01_betas_fithrf.json` (from scratch); `configs/environments/track_b.lock` synced from CSF (`89b00ee…`).

**T-005 criteria:** `voxel_order` [2,1,0]; `nsdgeneral` includes 1; imagery/design trials 720; all `.mat` readers recorded.

**Milestone IP-1:** exit criteria met on CSF; **IP-2 not started**. Recommend `post-implementation-review` after git commit of probe + sbatch + lock.

---

## 2026-10-28 — Milestone IP-2 S1 Ingest (code + laptop tests)

### T-010 NSD perception trials — PASS (laptop)
- **Verification:** `tests/unit/test_nsd_trials.py` (3 tests)

### T-011 Imagery trials (720 rows) — **REGRESSED** (2026-12-09 reproducibility review)
- **Laptop unit tests:** PASS on synthetic fixtures only (mask shape-based counting bug).
- **Repro** ([reproducibility-investigator](0987c5e5-ef2f-430d-acac-ec7b103bfc41)): official GLMsingle → **48/48/96** events per run type; **16** imagery trials/stimulus required; current `betas_per_*` + `RUN_BLOCK_SPECS` iteration **mislabels beta indices** while summing to 720.
- **Required:** Re-implement per plan § T-011 (`designmatrixGLMsingle.mat` authority + per-run `*_dm.mat` onset order); align unit fixtures with release-shaped dense dms; **execute-implementation-plan** in progress.

### T-012 Mask/beta reader — PASS (laptop)
- **Verification:** `tests/unit/test_betas_reader.py`

### T-013 S1 CLI/writer — PASS (laptop)
- **Verification:** `tests/unit/test_ingest_cli_s1.py` (smoke path, overwrite guard, atomic write)

### T-014 S1 production jobscript — BLOCKED (scaffold only)
- **Deliverable:** `scripts/csf/s1_ingest.sbatch` (array 1–8, `BETA_VERSION` from env)
- **Not run:** production sbatch per investigator gate (T-004b all subjects + v3 format probe)

### T-015 CSF integration — **PASS** (2026-12-09 PM, job **26202382**)
- **Deliverable:** `tests/integration/test_s1_real_data.py` (`@pytest.mark.csf_data`)
- **Jobs (history):** **26198020**, **26198095**, **26198335**, **26200258** (behav); **26201734** behav resync; **26202382** **PASS**
- **Gate:** T-015 **PASS** → investigator approval required for **T-014**

### T-004b note
- Job **23913251** COMPLETED (subj01 v3 smoke); full v3 re-sync + v3 probe still open.

### Milestone IP-2 status: **BLOCKED for T-014 production** / **code COMPLETE on laptop**

| Blocker | Resolution |
|---------|------------|
| v3 betas all 8 subjects | T-004b array submit after CSF SSH (see amendment 2026-12-09) |
| v3 format probe | Re-run `s1_probe.sbatch` with `BETA_VERSION=betas_fithrf_GLMdenoise_RR` after v3 on scratch |
| CSF integration T-015 | Push IP-2 commit; run csf_data pytest |

**Recommendation:** `post-implementation-review` for IP-2 code scope after CSF T-015 PASS; do **not** start IP-3 (S2).

---

## Amendment 2026-12-09 — T-004b parallel submit prep (investigator Abdullah)

**Request:** Complete v3 perception (8 subjects) + imagery v3; prefer parallel/batch on fast queue if feasible (not GPU — S3 I/O).

**SSH verification:** FAIL — `ssh -o BatchMode=yes csf3` → Permission denied (keyboard-interactive); ControlMaster absent. **Stopped before Slurm** per AGENTS.md.

**Artifacts added (laptop, push before CSF `git pull`):**

| File | Role |
|------|------|
| `scripts/csf/sync_m1_perception_sync.sh` | Shared one-subject perception sync |
| `scripts/csf/sync_m1_perception_array.sbatch` | `-p serial -a 1-8%8` → subj01…08 parallel |
| `scripts/csf/sync_m1_imagery_subj.sbatch` | One imagery subject |
| `scripts/csf/sync_m1_imagery_array.sbatch` | 8 parallel imagery v3 syncs |

**Deviations register:**

| ID | Plan text | Actual | Approval |
|----|-----------|--------|----------|
| D-T004b-parallel | Submit one perception subject at a time | Job array 8-way on `serial` | Investigator 2026-12-09 |

**Queue policy:** Do **not** use GPU partitions. **`multicore`** trial only if `squeue`/`scontrol` show no multi-day `Priority` wait (2026-10-26 history); default **serial** arrays.

**Slurm jobs submitted:** none (SSH blocker).

**Handoff commands:** `runs/execution_log.md` § 2026-12-09.

**Verdict:** T-004b **INCOMPLETE** — awaiting Duo login, `git pull`, array submit, post-hoc dryrun acceptance.

---

## Amendment 2026-12-09 (execute-implementation-plan) — T-004b arrays live

**SSH:** BatchMode PASS; `git stash` + pull **fd873f3**.

| Job | ID | Outcome |
|-----|-----|---------|
| Perception array | 26187272 | FAILED 127 (submit cwd=scratch) |
| Imagery array | 26187273 | FAILED 127 |
| Perception array (retry) | **26187311** | RUNNING |
| Imagery array (retry) | **26187312** | RUNNING |

**Retry root cause:** `REPO=${SLURM_SUBMIT_DIR}` resolved to scratch; scripts live in home repo only. Resubmit: `cd ~/comp30030-mirage-ablation && sbatch -D ~/scratch/... scripts/csf/sync_m1_*_array.sbatch`. Laptop patch: fixed `REPO` in array sbatches (unpushed).

**T-004b acceptance:** pending sacct **COMPLETED** all 16 array tasks → session counts + dryrun loop.

**Verdict:** T-004b **INCOMPLETE** — multi-hour sync RUNNING; acceptance not run.

---

## Amendment 2026-12-09 (cont.) — T-004b acceptance PASS

**Acceptance (execute-implementation-plan):** All perception subjects PASS (counts + dryrun); imagery 8/8 `betas_nsdimagery.hdf5`. Registry `beta_version_on_scratch` → v3 with note that v2 trees remain.

**Follow-on:** v3 `s1_probe.sbatch` job **26197737** submitted (`BETA_VERSION=betas_fithrf_GLMdenoise_RR`).

**Verdict:** T-004b **PASS**.

---

## Summary (IP-1 + IP-2)

- **IP-1:** COMPLETE on CSF
- **T-004b:** PASS 2026-12-09
- **IP-2 code tasks T-010–T-013, T-015 (file):** PASS laptop; T-014 scaffold only; production ingest **BLOCKED** until v3 probe + T-015
- **Next:** T-011 mapper fix (`execute-implementation-plan`) → `git push` → CSF T-015 → T-014 gate

**Chain verdict (2026-12-09 AM):** T-004b **PASS**; v3 probe **PASS**; T-015 **FAIL** (T-011 root cause); **B13** active.

**Chain verdict (2026-12-09 PM):** T-015 **PASS** (job **26202382**); behav resync **26201734**; **B13 resolved**. **Recommendation:** IP-2 CSF integration criteria met for T-015; `post-implementation-review`; T-014 awaits investigator gate.

### 2026-12-09 — T-011 / B13 remediation

- **Pre-execution:** Investigator authorized T-011 remediation only, including the targeted T-015 all-subject trial-table test. The prior 576 estimate in the plan is superseded for beta rows by the verified 720-row release and investigator instruction. T-003/T-005 prerequisites and D1 v3 data availability are recorded above; no D1–D8, frozen manifest, or T-014 changes.
- **Implementation:** Count only nonzero beta onsets in the official GLMsingle `stimulus` cells, in release run order; recover cues from the per-run dm at those TRs and cross-check cue/target pairs against the official workbook and MATLAB pair lists. Probe and mapper use the same event extraction. Synthetic matrices have the release dimensions and include non-onset TRs. The scoped CSF test also checks the v3 HDF5 trial-axis length without reading beta values.
- **Verification in progress:** A laptop metadata-only replay against the CSF copy of the official GLMsingle, run matrices and cue files returned all 12 blocks (48 vision, 48 imagery, or 96 attention events per block), beta indices 0–719, and 18 imagery groups of 16. The first focused synthetic run passed all 5 mapper tests, but its 3 S1 CLI tests were blocked by the laptop's PyArrow import (`pyarrow requires NumPy 2.0 or newer, found 1.26.4`); restoring the existing `requirements-track-b.txt` pin, not changing dependencies in git.
- **Laptop PASS:** Restored project pin `pyarrow==17.0.0` with NumPy 1.26.4; `python -m pytest tests/unit -q` returned **23 passed, 1 skipped**. No lint diagnostics on changed Python files. Remediation committed as `e635c8a`; CSF confirmation pending.
- **CSF submission:** Pulled `e635c8a` and submitted **26199912** (`multicore_small -n 4`, `test_trial_tables_all_subjects` only). `sacct -j 26199912 --format=JobID,State,ExitCode,Elapsed`; scratch log `runs/slurm-logs/pytest-26199912.out`.

### 2026-12-09 — T-015 gate (behav + trial tables)

| Step | Job / artifact | Result |
| ---- | -------------- | ------ |
| Scratch behav inventory | `ppdata/subjNN/behav/responses.tsv` | **2/8** present (subj01,05) before sync |
| `sync_m1_behav.sh` | **26201734** | **COMPLETED** `0:0` (~3:07); **8/8** verified |
| Post-`e635c8a` fail (pre-sync) | **26200258** | **FAILED** — missing subj02 behav |
| T-015 pytest (scoped) | **26202382** (serial; multicore **26202133** cancelled — StartTime ~2026-12-10) | **COMPLETED** `0:0`; **1 passed** in 176s |
| T-014 production S1 | — | **Not submitted** (investigator gate) |

- **T-015 verification:** **PASS** (acceptance: `test_trial_tables_all_subjects` all 8 subjects on CSF with v3 HDF5).
- **Deviation:** Partition `serial` for **26202382** (scoped test only; prior OOM **26198095** ran broader pytest path). Multicore queue deferred to next day.
- **Chain verdict (2026-12-09 PM):** T-015 **PASS**; **B13 resolved**; T-014 **blocked on investigator gate**. Recommend `post-implementation-review` for IP-2 scope.

---

## Amendment 2026-12-09 — T-015 smoke superseded by T-014 pilot (investigator Abdullah)

**Context (plan vs scratch):** Implementation plan **C1 / D1** (2026-10-27) always required **v3** (`betas_fithrf_GLMdenoise_RR`) for production S1; it allowed T-015 smoke on **v2** while only v2 was on scratch. **T-004b** completed 2026-12-09; v3 is production data on scratch. `test_s1_smoke_subj01_sessions_1_2` still passes `--beta-version betas_fithrf` (v2) and was not run on CSF after v3 sync.

**Trial-table gate (unchanged):** `test_trial_tables_all_subjects` on CSF job **26202382** — **PASS** (all 8 subjects, v3 imagery HDF5 axis, post-`e635c8a` mapper).

**Investigator decision:**

| ID | Plan text | Decision | Rationale |
|----|-----------|----------|-----------|
| **D-T015-smoke** | T-015 acceptance: full `test_s1_real_data.py` via pytest on CSF | **Trial tables = T-015 PASS**; **v2 smoke test not run** | Post–T-004b, v2 smoke does not validate production v3 ingest |
| **D-T014-pilot** | T-015 `test_s1_smoke` (subj01, limited sessions, `_smoke/`) | **T-014 pilot array task 1** on **v3**, **full sessions** for subj01, writes production layout under `data/processed/` (not `_smoke/`) | Same *intent* as smoke: prove S1 CLI + betas reader on real CSF data before array 2–8; stronger because D1 beta version and full trial count per subject |

**Approvals:** Investigator approved **T-014 pilot (subj01 only)** 2026-12-09 as equivalent to the smoke-test *idea* under post–T-004b conditions. **Full T-014 array (1–8)** remains gated on pilot `COMPLETED 0:0` + `s1_report.json` PASS.

**Plan prose:** Frozen implementation plan task specs are not edited; deviations recorded here and in `runs/execution_log.md` / `runs/registry.yaml` per `AGENTS.md`.

---

## 2026-12-09 — T-014 pilot submitted (subj01, array=1)

| Item | Value |
|------|--------|
| Task | T-014 pilot (not full array) |
| Git (laptop + CSF) | **78104e3** |
| Slurm job | **26206673** (`26206673_1`, subject `SLURM_ARRAY_TASK_ID=1` → subj01) |
| Beta | `betas_fithrf_GLMdenoise_RR` (D1) |
| Submit | `sbatch -D ~/scratch/comp30030-mirage-ablation --export=ALL,BETA_VERSION=betas_fithrf_GLMdenoise_RR --array=1 scripts/csf/s1_ingest.sbatch` |
| State at handoff | **RUNNING** (long job; no poll to completion) |
| Monitor | `sacct -j 26206673 --format=JobID,State,ExitCode,Elapsed,MaxRSS,End` |
| Log | `~/scratch/comp30030-mirage-ablation/runs/slurm-logs/s1-26206673_1.out` |
| Gate | Array tasks 2–8 **not** submitted |

**Verification (pending):** Pilot **COMPLETED** `0:0`; `s1_report.json` PASS for subj01 under scratch `data/processed/`.

---

## 2026-12-09 — T-014 pilot serial OOM; multicore retry

| Item | Value |
|------|--------|
| Failed job | **26206673_1** — **OUT_OF_MEMORY** `0:125`, elapsed **00:01:50**, partition **serial** |
| Evidence | Log `s1-26206673_1.out`: `python -m mirage_ablation.ingest.cli` **Killed**; Slurm `oom_kill` on batch step; MaxRSS batch step **186184K** |
| Action | **Do not** submit array 2–8; retry pilot only with more memory |
| Retry job | **26207001** (`26207001_1`, **multicore_small**, **-n 4**, req **mem=16G**) |
| Submit | `sbatch -p multicore_small -n 4 -D ~/scratch/comp30030-mirage-ablation --export=ALL,BETA_VERSION=betas_fithrf_GLMdenoise_RR --array=1 scripts/csf/s1_ingest.sbatch` |
| State at handoff | **PENDING** (`StartTime=Unknown`, `Reason=None` at submit) |
| Monitor | `sacct -j 26207001 --format=JobID,State,ExitCode,Elapsed,MaxRSS,End` |
| Log | `~/scratch/comp30030-mirage-ablation/runs/slurm-logs/s1-26207001_1.out` |

**Verification (still pending):** Retry **COMPLETED** `0:0`; `s1_report.json` PASS for subj01.

---

## Ad-hoc changes (pilot)

**2026-12-10 — T-014 pilot cancelled; S1 I/O fix (investigator → execute-implementation-plan)**

| Item | Detail |
|------|--------|
| Investigation | [2026-12-10 T-014 S1 per-trial HDF5 performance](../docs/analysis/2026-12-10-t014-s1-per-trial-hdf5-performance-investigation.md) |
| Prior pilot | **26207001** **CANCELLED** after ~19:22; corrupt partial `perception.h5.tmp` (~903–946 MB) |
| Root cause | Per-trial `betas[t]` on v3 HDF5 chunks `(750,1,1,1)`; secondary full-array NaN load |
| Code (T-012/T-013) | `betas.py`: one session read + vectorized mask/÷300; `s1_run.py`: chunked NaN scan; stderr per-session progress |
| Tests | Laptop `pytest tests/unit/test_betas_reader.py` — **5 passed** (incl. voxel-major chunk fixture) |
| CSF preflight | Delete `data/processed/betas/subj01/*.tmp` (+ stale `_smoke/subj01/*.tmp` if present); `git pull` |
| Pilot rerun | Job **26266949** (`26266949_1`, git **10c7517**, submitted 2026-12-10); log `runs/slurm-logs/s1-26266949_1.out` |

**Task verification (2026-12-10):**

| Task | Verdict | Evidence |
|------|---------|----------|
| T-012 betas reader | **PASS** | Session-batch `_masked_beta_matrix`; 5/5 unit tests |
| T-013 S1 writer hooks | **PASS** | `_count_dataset_nans`; stderr session lines |
| T-014 pilot submit | **PASS** (submitted) | Slurm **26266949**; scratch `subj01` tmp cleanup |

**baseline_sha:** `10c7517` (fix) · living docs `71c1d3a`  
**files_touched:** `mirage_ablation/ingest/betas.py`, `mirage_ablation/ingest/s1_run.py`, `tests/unit/test_betas_reader.py`, `docs/analysis/2026-12-10-t014-s1-per-trial-hdf5-performance-investigation.md`, `runs/registry.yaml`, `runs/execution_log.md`

---

## 2026-12-10 — Parity gate fix + T-014 pilot PASS (subj01)

| Item | Detail |
|------|--------|
| Investigation | [2026-12-10 T-014 S1 parity session1](../docs/analysis/2026-12-10-t014-s1-parity-session1-investigation.md) |
| Root cause | `parity_check_session_trial` applied `voxel_order` transpose to NIfTI slices already in native layout |
| Fix | `80979ca`: `_masked_nifti_native_vector` for NIfTI; HDF5 via `_masked_trial_vector` |
| Tests | Laptop `pytest tests/unit/test_betas_reader.py` — **6 passed** (`test_parity_nsd_hdf5_nifti_axis_mismatch`) |
| Prior pilot | **26266949** ingest OK; **FAIL** parity only (not production reader) |
| Pilot rerun | **26267574** (`26267574_1`) **COMPLETED** `0:0` ~10:12; perception ~473s 40/40 sessions |
| Acceptance | `s1_report.json` **`pass: true`**; `parity_session1` trials **0, 374, 749** all `match: true` |
| Gate | **B14:** array tasks **2–8 not submitted** — pilot PASS clears parity blocker; full array awaits investigator approval |

**Task verification:**

| Task | Verdict | Evidence |
|------|---------|----------|
| Parity fix (T-012) | **PASS** | 6/6 unit tests; CSF parity trials match |
| T-014 pilot subj01 | **PASS** | Slurm **26267574** `0:0`; scratch `s1_report.json` PASS |

**baseline_sha:** `80979ca`  
**files_touched:** `mirage_ablation/ingest/betas.py`, `tests/unit/test_betas_reader.py`, `docs/analysis/2026-12-10-t014-s1-parity-session1-investigation.md`, `runs/registry.yaml`, `runs/execution_log.md`

**2026-12-10 — IQG regression:** After `80979ca`, `tests/unit/test_ingest_cli_s1.py` synthetic session fixtures updated to NSD HDF5 `(T,2,1,0)` vs native NIfTI; laptop **9/9** (`test_ingest_cli_s1` + `test_betas_reader`). Commit **25f8aa5**.

---

## 2026-12-10 — T-014 production array 1–8 (B14 approved)

| Item | Detail |
|------|--------|
| Approval | Investigator **B14** — full array **1–8** after pilot **26267574** PASS |
| Job | **26268040** (`--array=1-8%4`, `multicore_small -n 4 --mem=16G`, v3, `--overwrite`) |
| Monitor | `sacct -j 26268040 --format=JobID,State,ExitCode,Elapsed,MaxRSS,End -P` |
| Acceptance (pending) | 8/8 `COMPLETED 0:0`; eight `data/processed/betas/subjNN/s1_report.json` `pass: true` |

---

## 2026-12-10 — T-014 ROI data blocker + M1 ROI prerequisite (formalized)

| Item | Detail |
|------|--------|
| **Failure** | **26268040_2** **FAILED** ~1 min — `FileNotFoundError` / missing `ppdata/subj02/func1pt8mm/roi/nsdgeneral.nii.gz` (only subj01 ROI on scratch from earlier M0 work) |
| **Scope** | **26268040_[3-8%4]** **CANCELLED** to avoid repeat failures; **26268040_1** subj01 continued |
| **Ad-hoc remediation** | `aws s3 sync` ROI trees **subj02–08** from `s3://natural-scenes-dataset/nsddata/ppdata/subjNN/func1pt8mm/roi/` (~1.7 MiB/subject); all eight subjects verified |
| **Resubmit** | **26268187** `--array=2-8%4` (same partition/mem/v3, parent **26268040**) |
| **Prerequisite (ops)** | Before any full T-014 array: run **`scripts/csf/sync_m1_roi_array.sbatch`** (or per-subject `sync_m1_roi_subj.sbatch`). T-004b perception sync **does not** include `nsddata/ppdata/.../roi/`. |
| **Code gate** | `run_s1_subject` in `s1_run.py` fails fast with clear error if `nsdgeneral.nii.gz` missing |
| **Docs** | `docs/execution/data-and-compute-prerequisites.md`, `docs/CSF/csf-environment.md` |
| **Artifacts** | `scripts/csf/sync_m1_roi.sh`, `sync_m1_roi_array.sbatch`, `sync_m1_roi_subj.sbatch`; `s1_run.py` ROI preflight |
| **T-014 poll (partial)** | subj01 **PASS** (26268040_1); subj03 **PASS** (26268187_3); subj02 retry running; subj04 **FAIL** git pull (26268187_4); 5–8 in flight |

---

## 2026-12-10 — T-014 production closeout (8/8 PASS)

| Item | Detail |
|------|--------|
| **CSF git** | Home repo **`0127fdf`** (`git pull` after laptop push; fixes `s1_ingest.sbatch` git pull for array workers) |
| **Poll** | **26268187** tasks 2,3,5–8 **COMPLETED** `0:0`; **26268187_4** **FAILED** `1:0` ~6s (no ref before push) |
| **Resubmit** | **26269125** `--array=4` only (subj04); **26269125_4** **COMPLETED** `0:0` ~7:48 |
| **Acceptance** | 8/8 `~/scratch/.../runs/20261210-s1-shared-subjNN/s1_report.json` **`pass: true`**; `data/processed/betas/subjNN/{perception,imagery}.h5` verified |
| **Verdict** | **T-014 production S1 ingest PASS** — no full-array resubmit; subjects already PASS left untouched |

| Subj | Slurm task | Exit | `s1_report.pass` |
|------|------------|------|------------------|
| 01 | 26268040_1 | `0:0` | true |
| 02 | 26268187_2 | `0:0` | true |
| 03 | 26268187_3 | `0:0` | true |
| 04 | 26269125_4 | `0:0` | true |
| 05 | 26268187_5 | `0:0` | true |
| 06 | 26268187_6 | `0:0` | true |
| 07 | 26268187_7 | `0:0` | true |
| 08 | 26268187_8 | `0:0` | true |

## 2026-12-10 — IP-2 IQG re-run (T-014 + M1 ROI slice)

| Item | Detail |
|------|--------|
| Initial gate | `docs/quality_gates/2026-12-10-t014-m1-roi-track-b-ingest-implementation-quality-gate.md` — **FAIL** (T-013 synthetic e2e after parity fixes) |
| Unblock | **`25f8aa5`** / **`e4a3648`** — `test_ingest_cli_s1.py` `s1_layout` NSD axis pairing |
| Re-run | [T-014 IQG re-run](3ff7ac7a-c040-4af5-a648-44acd1e96d5f) **PASS** — `docs/quality_gates/2026-12-10-t014-m1-roi-track-b-ingest-implementation-quality-gate-rerun.md` (`fa559fe..e4a3648`, laptop **9/9** ingest unit tests) |
| PIR | [PIR IP-2 T-014 S1 slice](bfc3bfc0-c417-4741-a377-2b1744fd0a26) — **acceptable to proceed**; review `post_implementation_reviews/2026-12-10-perception-imagery-latent-ablation-s1-s4-ip2-t014-s1-ingest-review.md` |
| Doc reconciliation | [IP-2 T-014 PIR doc reconciliation](11037929-c08d-4632-8b1f-df556dfbdc8a) — plan **v1.1**, CSF S1 partition, registry provenance |

---

## 2026-12-10 — Tracked task **T-031-M1** (M1 HF weights → gate S3)

| Item | Detail |
|------|--------|
| **Task ID** | **`T-031-M1`** — production execution of plan **T-031** (full selective Hugging Face / MIRAGE frozen weights on CSF scratch) |
| **Decision** | **D_T031_M1_hf_weights_before_s3** — must **COMPLETE** before S3 production (T-032 GPU embedders, T-036 array); **does not** gate S2 |
| **Registry** | `runs/registry.yaml` → `pipeline_order`, `implementation_decisions`, `milestones.M1_data_ready.scheduled_clearance` |
| **Parallel** | **IP-3 S2** (T-020–T-024 preprocess) may start after IP-2; shares timeline with T-031-M1 only (no data dependency) |
| **Sequence** | IP-2 S1 ✅ → **(IP-3 S2 ∥ T-031-M1)** → IP-4 S3 (blocked until T-031-M1 + T-030 + trial tables from IP-2) |
| **Scope** | Profiles `s3_mirage` (stage C, effnet, previewer, VDVAE), `s3_mindeye`, Hub `s3_clip` (ViT-L/14 + bigG — **B11** audit path); partial job **23495715** superseded |
| **Clears** | `mirage_hf_weights_incomplete`; enables B11 weights re-run and S3 offline CLIP probes |
| **Status** | **COMPLETE** — [T-031-M1 HF job failure fix](1386577d-1880-40d6-92e7-eab0ca14640f); jobs **26271861** FAILED (transformers probe) → **26272242** PASS (`HF_SKIP_DOWNLOAD=1`, **11:58**); fix **`0d6f984`**, docs **`ba958da`**; manifest **63 files** populated |
| **IQG** | [IQG T-031-M1 HF weights slice](98eed154-eaf7-48f9-9dec-378dcc210d97) **PASS** — `fa4341f` / **`267fa6b`** (live CSF); report `docs/quality_gates/2026-12-10-t031-m1-frozen-weights-implementation-quality-gate.md` |
| **Ops note** | If `~/comp30030-mirage-ablation/manifests/model_weights_manifest.json` shows `empty` + Mac `root`, re-run `s0_populate_manifests.py --weights-manifest` on CSF with `MIRAGE_ABLATION_DATA_ROOT=$SCRATCH/data` only (do not run on laptop without env) |
| **PIR** | `post_implementation_reviews/2026-12-10-perception-imagery-latent-ablation-s1-s4-t031-m1-frozen-weights-review.md` — acceptable to proceed with doc reconciliation |
| **Doc reconciliation** | `docs/documentation_reconciliations/2026-12-10-perception-imagery-latent-ablation-s1-s4-t031-m1-frozen-weights-documentation-reconciliation.md` |

---

## Slice boundary — T-031-M1 (HF frozen weights)

| Field | Value |
|-------|--------|
| `baseline_sha` | `c2722a8` (first T-031 code commit; profiles + sbatch) |
| `end_sha` | `0d6f984` |
| `checkpoint_commit` | `0d6f984` |
| `files_touched` | `requirements-track-b.txt`, `scripts/csf/hf_selective_download.py`, `scripts/csf/hf_selective_download.sbatch`, `scripts/csf/create_track_b_env.sbatch`, `runs/registry.yaml`, `runs/execution_log.md` |

### T-031-M1: Fetch frozen S3 inputs (production)
- **Status:** **PASS**
- **Started:** 2026-12-10
- **Slurm (failed):** **26271861** `1:0` — downloads OK; probe `ModuleNotFoundError: transformers`
- **Slurm (pass):** **26272242** `0:0` in 11:58; `HF_SKIP_DOWNLOAD=1`; log `~/scratch/comp30030-mirage-ablation/runs/slurm-logs/hf-26272242.out`
- **Profiles:** `s3_mirage`, `s3_mindeye`, `s3_clip` (downloads on 26271861; retry probe+manifest only)
- **Manifest authority:** JSON `~/comp30030-mirage-ablation/manifests/model_weights_manifest.json` (**populated**, 63 artifacts); hashes from scratch `data/frozen_weights`
- **Verification:** offline CLIP probe both Hub repos
- **Deviations:** retry via `--skip-download` after partial job; sbatch `pip install -r requirements-track-b.txt` when `transformers` absent (aligns with CPU pin)

## 2026-12-10 — T-031-M1 completion amendment

| Check | Result |
|-------|--------|
| Fix commit | `0d6f984` |
| Acceptance | PASS |
| `mirage_hf_weights_incomplete` | **cleared** |

---

## Slice boundary — IP-3 Phase 2 (S2 preprocess T-020–T-024)

| Field | Value |
|-------|--------|
| `baseline_sha` | `e4a3648936aff067033e8467e5a9f245058ab898` |
| `end_sha` | `b9e2c7c` (includes IQG fix; S2 feature checkpoint `2bc1ad6`) |
| `checkpoint_commit` | `2bc1ad6` — S2 feature; `b9e2c7c` — IQG remediation |
| `files_touched` | `mirage_ablation/ingest/preprocess.py`, `mirage_ablation/ingest/s2_run.py`, `mirage_ablation/ingest/cli.py`, `scripts/csf/s2_preprocess.sbatch`, `tests/unit/test_preprocess.py`, `tests/unit/test_preprocessing_no_imagery_leak.py`, `tests/unit/test_ingest_cli_s2.py`, `docs/quality_gates/2026-12-10-ip3-s2-preprocess-implementation-quality-gate.md`, `docs/CSF/csf-environment.md`, `runs/registry.yaml`, `runs/execution_log.md` |

### T-020: Perception normalisation
- **Status:** PASS
- **Verification:** `tests/unit/test_preprocess.py` (numpy ref, HDF5 `betas` contract, Setting B raises on live audit); CSF + laptop leak tests
- **Acceptance criteria met:** stats ref `atol=1e-6`; `betas` dataset float32 row order; `SettingBUnavailable` on `pending_weights` audit

### T-021: Imagery per-run z-score and mean16
- **Status:** PASS
- **Verification:** block mean≈0 std≈1 tests; `ImageryRepCountError` on 15 reps; CSF production `imagery_mean16.npz` shape `(18, V_s)` all `n_reps==16`

### T-022: Leakage unit test
- **Status:** PASS
- **Verification:** `python -m pytest tests/unit/test_preprocessing_no_imagery_leak.py -q` — laptop **6/6**; CSF **6/6** (with `test_preprocess.py`)

### T-023: S2 CLI
- **Status:** PASS
- **Verification:** `tests/unit/test_ingest_cli_s2.py`; `--norm-setting B` exits 1 + `SettingBUnavailable` stderr

### T-024: S2 production jobscript and run
- **Status:** PARTIAL (artefacts PASS; Slurm plan checkbox **open** until green array)
- **Verification:** `scripts/csf/s2_preprocess.sbatch` added (`--overwrite` on CLI); array **26271590** all tasks **FAILED** `1:0`/`128:0` (~5s, `git pull` in sbatch). **Remediation:** manual serial `python -m mirage_ablation.ingest.cli --stage S2 ...` subjects 1–8 on **CSF login nodes** → **8/8** `s2_report.json` **`pass: true`** (initial deploy via **scp**; commits **`2bc1ad6`** + IQG **`b9e2c7c`** now on `origin/main`).
- **Production provenance:** scratch H5 attrs / reports likely stamped **`2bc1ad6`** short hash (manual run before IQG fix); **`b9e2c7c`** changes idempotency guards only — **full S2 re-run not required** unless attrs audit fails (spot-check one subject recommended).
- **Slurm resubmit (optional, closes plan checkbox):** after CSF home `git reset --hard origin/main` (see `docs/CSF/csf-environment.md` § Home clone vs scratch):
  `sbatch -D ~/scratch/comp30030-mirage-ablation --dependency=afterok:26268187 --export=ALL,BETA_VERSION=betas_fithrf_GLMdenoise_RR,NORM_SETTING=A ~/comp30030-mirage-ablation/scripts/csf/s2_preprocess.sbatch`
- **Deviation (logged):** production not via green Slurm array; login-node serial CLI vs AGENTS “no compute on login nodes”; `s2_preprocess.sbatch` uses `git pull --ff-only` warn-continue

## Milestone Record — IP-3 S2 Preprocess

| Milestone | Status | Date | Notes |
|-----------|--------|------|-------|
| IP-3 S2 Preprocess | **COMPLETE** | 2026-12-10 | Setting A 8/8; Setting B **DEFERRED** (B11) |

## Deviations Register (IP-3)

| # | Task | What Changed | Reason | Approved By |
|---|------|--------------|--------|-------------|
| 1 | T-024 | CSF deploy via `scp`; manual CLI not sbatch array | Laptop slice uncommitted; `26271590` git pull failure | logged — investigator to commit/push |
| 2 | T-024 | `s2_preprocess.sbatch` `git pull --ff-only` + warn continue | Avoid hard-fail when home diverges | operational fix in slice |
| 3 | T-024 | Manual S2 on CSF **login nodes** (not `sbatch`) | Array failed; serial CLI remediation same session | logged — prefer green `s2_preprocess.sbatch` resubmit (PIR §5) |

## Summary (IP-3 Phase 2)

- **Tasks completed:** 5 / 5 code tasks; T-024 Slurm acceptance **PARTIAL** (production outputs PASS via manual path)
- **Checkpoint / gate:** slice commits **`2bc1ad6`** (S2 feature) + **`b9e2c7c`** (IQG) on `origin/main`; [IQG PASS](docs/quality_gates/2026-12-10-ip3-s2-preprocess-implementation-quality-gate.md) — prior “commit + IQG” recommendation **superseded**
- **Open operational:** optional green `s2_preprocess.sbatch` array after home reconcile (T-024 plan checkbox)

## 2026-12-10 — IQG remediation (`s2_run.py`)

| Item | Detail |
|------|--------|
| Gate | Initial **FAIL** (implementation-quality-gate subagent) → **PASS** after fix; report `docs/quality_gates/2026-12-10-ip3-s2-preprocess-implementation-quality-gate.md` |
| Code | `s2_outputs_exist` requires all four artifacts; perception/imagery parquet vs HDF5 row guards |
| Tests | **16/16** S2 unit tests (`python3 -m pytest`) |
| Fix commit | **`b9e2c7c`** pushed |
| IQG re-run | [IQG re-run IP-3 S2](f2afeebc-ee01-4c0e-91c1-21eb8716a7cb) **PASS** (`2bc1ad6..b9e2c7c`, 16/16 pytest, 4b no open high/medium) |
| PIR | `post_implementation_reviews/2026-12-10-perception-imagery-latent-ablation-s1-s4-ip3-s2-preprocess-review.md` (**`de8cae9`**) — acceptable with reconciliation |
| IP-3 code `end_sha` | **`b9e2c7c`** (S2 **`2bc1ad6`** + IQG fix) |

## Reconciliation Change Log

| Version | Date | Change | Classification | Source |
|---|---|---|---|---|
| v1.1 | 2026-12-10 | IP-3 slice boundary, T-024 narrative, deviations, summary aligned to pushed SHAs and IQG PASS | Alignment | [Post-implementation review 2026-12-10](../post_implementation_reviews/2026-12-10-perception-imagery-latent-ablation-s1-s4-ip3-s2-preprocess-review.md), §8 |
| v1.2 | 2026-12-10 | T-031-M1 slice boundary + completion amendment merged from `docs/implementation_plans/` mirror; `baseline_sha` = `c2722a8`; manifest authority on CSF home | Alignment, Correction | [PIR 2026-12-10 T-031-M1](../post_implementation_reviews/2026-12-10-perception-imagery-latent-ablation-s1-s4-t031-m1-frozen-weights-review.md), §8 |
| v1.3 | 2026-12-10 | IP-4 S3 T-030–T-035 laptop PASS; T-036 / CSF GPU pending slice push | Evolution | This log § IP-4 slice |
| v1.4 | 2026-12-10 | IP-4 remediation narrative merged; slice SHAs `500d7f2`/`ebecb34`; IQG PASS + PIR; IP-4 deviations register | Alignment, Correction | [PIR 2026-12-10 IP-4 S3](../post_implementation_reviews/2026-12-10-perception-imagery-latent-ablation-s1-s4-ip4-s3-targets-review.md), §8 |

---

## Slice boundary — IP-4 Phase 3 (S3 targets T-030–T-036)

| Field | Value |
|-------|--------|
| `baseline_sha` | `500d7f2913d1ffd3a4c2c9c388cf288753cd88c2` |
| `mirage_fork_commit` | `7dbc13fb888df0845ea40c4a8c7375cf0bce626f` |
| `stablecascade_commit` | `7a7d341f729ccaa042920a1fac3e7b9326079aca` |
| `checkpoint_commit` | `ebecb34` (T-036 finalize short-circuit; science authority for IP-5) |
| `slice_commits` | `500d7f2` → `876d9d9`, `81054f6`, `0784c15`, `13984e3`, `f1b85c2`, `3f82ef2`, `ebecb34` |
| `files_touched` | `third_party/*` (submodules D7), `mirage_ablation/mirage_compat/`, `mirage_ablation/targets/`, `mirage_ablation/provenance.py`, `scripts/csf/s3_targets.sbatch`, `setup_s3_submodules.sh`, `tests/unit/test_*`, `tests/integration/test_embedders_gpu.py` |

### T-030 — Submodule pins
- **Status:** PASS (laptop + CSF `git submodule status`)
- **D7:** `runs/registry.yaml` → `implementation_decisions.D7_mirage_stablecascade_submodules`

### T-032 — Embedders
- **Status:** **PASS** — unit + CSF GPU Slurm **26276444** `COMPLETED 0:0` (`test_embedders_gpu` 1 passed)

### T-033 / T-034 / T-035
- **Status:** PASS (laptop + CSF real-data **2026-12-10**); `targets_meta.json` four heads, N=69566, 6 D4 exceptions

### T-036 — Production array
- **Status:** **PASS** — **26278489** tasks 0/1/3 `0:0`; task 2 OOM → **26281895** finalize @ **`ebecb34`** `0:0`
- **Prior failures:** **26276516** git pull; **26277909** UTF-8; **26278489_2** OOM on embedder resume
- **Checkpoint:** `ebecb34` (resume finalize short-circuit in S3 CLI)

**Laptop:** `pytest tests/unit` **54 passed, 1 skipped** (2026-12-10 post-slice; IQG @ `9d475d7`)

## Deviations Register (IP-4)

| # | Task | What Changed | Reason | Approved By |
|---|------|--------------|--------|-------------|
| 1 | T-036 | Multiple Slurm arrays + **`sbatch --array=2`** finalize | Git dirty home (**26276516**), UTF-8 provenance (**26277909**), OOM on resume (**26278489_2**) | Accepted operational remediation — RCA + registry |
| 2 | T-032 | CSF `embedders.py` scp hotfix before **`876d9d9`** push | GPU norm fix needed before production encode | Accepted ops (IP-3 class) — prefer push-then-pull |
| 3 | T-032 / env | Manual GPU packages on scratch env beyond frozen `track_b.lock` | StableCascade import on **26275146** | Accepted technical debt until `create_track_b_env` + lock commit |
| 4 | T-034 | `finalize_complete_head` skips embedder when `rows_done==N` | OOM loading embedder on complete `retrieval_hidden.h5` | Accepted intended behaviour (**`ebecb34`**) |
| 5 | T-036 | `--determinism-probe` on production sbatch | Operational guard; contributed to high RSS on resume | Accepted — document prod vs smoke (drop on resume TBD) |
| 6 | T-036 | `s3_targets.sbatch` stash/checkout/`pull --ff-only` warn-continue | Unblock dirty CSF home | Accepted; IQG 4b High manifest scratch backup **landed** post-PIR |

## Summary (IP-4 Phase 3)

- **Tasks completed:** T-030–T-035 laptop + CSF; T-036 production **PASS** (split finalize job)
- **Checkpoint / gate:** [IQG PASS](../docs/quality_gates/2026-12-10-ip4-s3-targets-implementation-quality-gate.md) (2026-12-10; slice `500d7f2..ebecb34`) — prior “recommend IQG” **superseded**
- **PIR:** [IP-4 S3 targets](../post_implementation_reviews/2026-12-10-perception-imagery-latent-ablation-s1-s4-ip4-s3-targets-review.md) — acceptable with reconciliation (this v1.4 entry)
- **Open operational:** optional CSF `create_track_b_env` `INSTALL_GPU=1` to align scratch env with `requirements-track-b-gpu.txt` / `track_b.lock`

## 2026-12-10 — IP-4 S3 CSF (`checkpoint_commit: 500d7f2`)

| Task | Status | Verification |
|------|--------|----------------|
| CSF `git pull` @ `500d7f2` + submodules + `setup_s3_submodules.sh` | PASS | Home HEAD `500d7f2`; MIRAGE/StableCascade SHAs per D7 |
| track_b GPU env (`INSTALL_GPU=1`) | PASS | Slurm **26275146** `COMPLETED 0:0` |
| **T-032** GPU integration | **PASS** | Slurm **26276444** `COMPLETED 0:0`; `test_embedders_four_images` 1 passed |
| **T-036** `s3_targets.sbatch` | **PASS** | Array **26278489** (tasks 0/1/3 `0:0`; task 2 OOM) + **26281895** finalize @ **`ebecb34`** |
| T-034 acceptance (4× heads complete) | **PASS** | `targets_meta.json` 4 heads, N=69566, 6 D4 exceptions; all HDF5 `rows_done=69566` |

**Blockers / follow-up:** None for git-pull fast-fail; optional formalize GPU env pins via `create_track_b_env` + `track_b.lock` commit.

**Deviations:** CSF `embedders.py` hotfix was scp before **`876d9d9`**; **`0784c15`** hardens sbatch git sync; manual `pip install` / numpy-onnx pin on scratch env beyond frozen `track_b.lock`.

## 2026-12-10 — T-036 array 26276516 remediation (`0784c15`)

| Step | Result |
|------|--------|
| Root cause | `s3_targets.sbatch` bare `git pull` + `set -e`; dirty `embedders.py` on CSF home |
| Sbatch fix | Stash `model_weights_manifest.json`; checkout `embedders.py` / `track_b.lock`; `pull --ff-only` warn-continue; `stash pop` manifest |
| CSF home reconcile | Manual same pattern; HEAD **`0784c15`**; manifest hashes preserved (uncommitted) |
| Resubmit | Array **26277909**; **26277909_0 RUNNING** past pull phase; **1–3 PENDING** `QOSGrpGRES` |

## 2026-12-10 — T-036 array 26277909 post-encode UTF-8 (`13984e3`)

| Step | Result |
|------|--------|
| Root cause | `_load_registry()` `Path.read_text()` without `encoding=utf-8`; CSF ASCII locale vs UTF-8 `registry.yaml` comment (em dash) |
| Encode | **PASS** for **image_cls**, **text**, **retrieval_hidden** (`rows_done=69566`); failure at `new_run_record` after `write_targets_meta` |
| Cancel | Tasks **2–3** scancel (avoid wasted GPU); **vdvae.h5** corrupt from mid-write cancel |
| Fix | **`13984e3`** — explicit UTF-8 on registry/sidecar/run.json reads + unit test |
| Resubmit | Array **26278489** @ **`13984e3`**, `--resume` |

## 2026-12-10 — T-036 array 26278489 + retrieval finalize 26281895 (`ebecb34`)

| Step | Result |
|------|--------|
| Array **26278489** | Tasks **0,1,3** **COMPLETED** `0:0`; task **2** **OUT_OF_MEMORY** `0:125` (~83GB RSS) — embedder load on fully encoded `retrieval_hidden.h5` |
| Code fix | **`ebecb34`** — `finalize_complete_head`: skip `MirageEmbedders` when `--resume` and `rows_done==N`; chunked NaN scan |
| Resubmit | **`sbatch --array=2`** → **26281895** **COMPLETED** `0:0` (~7m19s, ~17GB RSS) |
| T-034 / T-036 | **PASS** — four heads in `targets_meta.json`; scratch run `20261210-s3-shared-train-only` |

## 2026-12-10 — IP-4 S3 CSF continuation (summary table)

| Item | Slurm / evidence |
|------|------------------|
| track_b GPU env (`INSTALL_GPU=1`) | **26275146** `COMPLETED 0:0` |
| T-032 GPU gate | **26276444** `COMPLETED 0:0` |
| T-036 production (failed) | **26276516** all tasks `1:0` ~1–4s — `git pull` + dirty `embedders.py` |
| T-036 production (retry 1) | **26277909** @ **`0784c15`** — encode OK, provenance UTF-8 fail |
| T-036 production (retry 2) | **26278489** @ **`13984e3`** — 3/4 PASS, task 2 OOM |
| T-036 retrieval finalize | **26281895** `array=2` @ **`ebecb34`** `COMPLETED 0:0` |

**Commits:** **`876d9d9`** embedders float32 L2 norm; **`0784c15`** `s3_targets.sbatch` git sync; **`13984e3`** provenance UTF-8; **`ebecb34`** S3 resume finalize.

**IP-4 slice verdict:** **COMPLETE** — IQG **PASS** + PIR (**`baseline_sha` `500d7f2`**, **`checkpoint_commit` `ebecb34`**).

---

## Slice boundary — IP-5 S4 splits + HG-1 (2026-12-10)

| Field | Value |
|-------|--------|
| `baseline_sha` | `d30adb2` |
| `checkpoint_commit` | `fef1554` (production Slurm **26285151**) |
| `remediation_checkpoint` | `1dd94ad` (IQG 4b High; no CSF S4 resubmit) |
| `end_sha` | `1dd94ad` (code); production artefact remains `fef1554` |
| `files_touched` | `mirage_ablation/splits/*`, `scripts/preflight.py`, `scripts/csf/s4_splits.sbatch`, `tests/unit/test_splits.py`, `tests/unit/test_leakage_checklist.py`, `runs/20261210-s4-production/*`, `runs/registry.yaml` |

### T-040 — Split index builder
- **Status:** PASS
- **Verification:** CSF Setting A `train_indices` 191882 rows; MIRAGE parity in `split_meta.json`; scratch path `splits/4c6f3f8ea8db/setting_a/`

### T-041 — S4 CLI
- **Status:** PASS
- **Verification:** Setting A exit 0; Setting B exit 2 (B11); upstream `beta_version` gate; mixed `git_commit` attrs → WARNING only

### T-042 — `test_splits.py`
- **Status:** PASS — laptop **13/13**; CSF unit suite **67 passed**, 1 skipped (job **26285151**)

### T-043 — Leakage checklist
- **Status:** PASS — production **10 PASS**, **L3/L7 DEFERRED**, **0 FAIL**, exit 0

### T-044 — S4 production sbatch
- **Status:** PASS — Slurm **26285151** **COMPLETED** `0:0` (~4m33s); prior fails **26284427**, **26284481**, **26284603**, **26284751**

### T-051 — Registry / logs
- **Status:** PASS — HG-1 signed **2026-12-11**; `milestones.M1_data_ready` **complete**; `tracks.B.package_status: s1_s4_implemented`; D2/D6/D8 recorded; `runs.registry.yaml` → `runs:` index for S4 + leakage run IDs (scratch authority); IP-5 PIR **2026-12-11** acceptable with reconciliation

### HG-1 review packet (plan §10)

**Index:** `runs/20261210-s4-production/README.md` (§10 checklist). **Decisions snapshot:** `runs/20261210-s4-production/decisions_snapshot.yaml`.

| Artifact | Location |
|----------|----------|
| Packet index | `runs/20261210-s4-production/README.md` |
| `leakage_checklist.json` | Repo: `runs/20261210-s4-production/leakage_checklist.json`; CSF scratch: `/net/scratch/z29707aj/comp30030-mirage-ablation/runs/20261210-hg1-leakage-setting_a/leakage_checklist.json` |
| pytest JUnit XML | `runs/20261210-s4-production/pytest.xml` (CSF unit suite from job **26285151**) |
| `split_meta.json` | Repo: `runs/20261210-s4-production/split_meta.json`; scratch splits: `/net/scratch/z29707aj/comp30030-mirage-ablation/data/processed/splits/4c6f3f8ea8db/setting_a/split_meta.json` (+ parquets alongside) |
| `s1_report.json` ×8 | `/net/scratch/z29707aj/comp30030-mirage-ablation/runs/20261210-s1-shared-subjNN/s1_report.json` (`NN` = 01–08) |
| `s2_report.json` ×8 | `/net/scratch/z29707aj/comp30030-mirage-ablation/runs/20261210-s2-setting_a-subjNN/s2_report.json` (`NN` = 01–08) |
| `targets_meta.json` | `/net/scratch/z29707aj/comp30030-mirage-ablation/data/processed/targets/targets_meta.json` |
| Decisions D1–D8 | `runs/registry.yaml` → `implementation_decisions`; snapshot in packet `decisions_snapshot.yaml` |

### Deviations (IP-5)

| # | What | Reason |
|---|------|--------|
| 1 | Upstream `git_commit` mismatch → WARNING not FAIL | S1/S2/S3 produced under different SHAs; D1 `beta_version` consistent |
| 2 | CSF `s0_populate_manifests --weights-manifest` during T-044 remediation | L9 caption sha vs stale manifest entry (`.metadata` false match) |

### Summary (IP-5)

- **Status:** **IMPLEMENTATION COMPLETE** — IQG **PASS** (`docs/quality_gates/2026-12-11-ip5-s4-splits-implementation-quality-gate-rerun.md`, `fef1554`→`1dd94ad`); HG-1 **signed 2026-12-11**; PIR `post_implementation_reviews/2026-12-11-perception-imagery-latent-ablation-s1-s4-ip5-s4-splits-review.md`. Track B S5+ production per study execution plan **after** Track A S12 / **HG-2**.

---

## Ad-hoc — IQG remediation IP-5 S4 (2026-12-11)

**Authority:** `docs/quality_gates/2026-12-10-ip5-s4-splits-implementation-quality-gate.md` blockers 1–2 (4b High). **Checkpoint context:** `fef1554`; baseline `d30adb2`. **Uncommitted** workspace @ `7843b4b` (docs-only on `main` before remediation).

| Fix | File(s) | Change |
|-----|---------|--------|
| 4b High #1 — T-040 | `mirage_ablation/splits/cli.py` | `verify_mirage_train_parity()` runs **Setting A only**; Setting B records `mirage_parity.skipped` (R4 scope unchanged). |
| 4b High #2 — T-043 L3 | `mirage_ablation/splits/leakage.py` | `l3_setting_b_holdout()` validates B holdout when `train_indices.parquet` exists under `setting_b` and `clip_audit_status == complete`, **independent of** `--setting`; incomplete audit + B artefact → **FAIL**; else **DEFERRED** `setting_b_unavailable:B11`. |
| Tests | `tests/unit/test_splits.py`, `tests/unit/test_leakage_checklist.py` | Setting B skips parity in `run_s4`; L3 PASS/DEFERRED/FAIL matrix. |

**Verification (2026-12-11):** `python3 -m pytest tests/unit/test_splits.py tests/unit/test_leakage_checklist.py -q` → **18 passed** (was 13). **No CSF `s4_splits.sbatch` resubmit** (Setting A production artefact unchanged; fixes affect Setting B CLI post-B11 and L3 when B splits exist).

**Verdict:** **COMPLETE** (remediation slice) — committed **`1dd94ad`** on `origin/main` (merged 2026-12-11; doc follow-ups **`097b0ac`**, **`0306c66`**, IQG re-gate **`dff74dd`**). Re-run **`implementation-quality-gate`** **PASS** — `docs/quality_gates/2026-12-11-ip5-s4-splits-implementation-quality-gate-rerun.md`.

---

## B8 — Track A vendoring (operational follow-on, 2026-12-11)

**Scope:** Execution plan B8 / TA.1 scaffold only (not IP-6 ingest; not TA.2–TA.5 GPU). **Baseline SHA:** `a86fbd3`.

| Deliverable | Status | Verification |
|-------------|--------|----------------|
| `track_a/*.ipynb` vendored @ D7 `7dbc13fb888df0845ea40c4a8c7375cf0bce626f` | PASS | sha256 match `track_a/VENDORED.json` vs `third_party/MIRAGE/src` |
| `configs/track_a/paths.yaml` | PASS | CSF scratch S1–S4 paths + manifest hash log |
| `scripts/track_a_gate.sh --step verify-env` | PASS (scaffold) | Laptop exit **2** `MISSING_ENV` with CSF submit hint |
| `configs/environments/track_a.lock` + `create_track_a_env.sbatch` | PASS | Pre-freeze pins; full freeze on CSF job COMPLETE |
| Living docs (`registry`, execution logs, `csf-environment.md`) | PASS | B8 blocker cleared; M2 pending TA runs |

**Files touched:** `track_a/`, `configs/track_a/`, `configs/environments/track_a.lock`, `requirements-track-a*.txt`, `scripts/track_a_gate.sh`, `scripts/csf/create_track_a_env.sbatch`, `artifacts/reproduction_gate/mirage_notebook/.gitkeep`, `runs/registry.yaml`, `runs/execution_log.md`, study execution log.

**IQG:** initial FAIL → remediation `28bbecc` → re-gate **PASS** (`docs/quality_gates/2026-12-11-b8-track-a-vendoring-implementation-quality-gate-rerun.md`). **PIR:** `post_implementation_reviews/2026-12-11-perception-imagery-latent-ablation-b8-track-a-vendoring-review.md`. **Next:** CSF `create_track_a_env.sbatch` → TA.1 `verify-env` → `execute-experiment` TA.2+.
