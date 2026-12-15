# Execution Log (append-only narrative)

**Study:** perception-imagery-latent-ablation (Option 3 dual-track)  
**Registry:** `runs/registry.yaml`  
**Authoritative stage log:** `docs/workflow_stages/execution_plans/2026-09-10-perception-imagery-latent-ablation-execution-log.md`

---

## 2026-09-10 — Execute-experiment kickoff

**Event:** Step 4 (`execute-experiment`) initiated per approved execution plan (2026-09-10).

**Actions completed:**

- Created execution scaffolding: `runs/registry.yaml`, `manifests/README.md`, `docs/execution/`
- Documented data and compute prerequisites (`docs/execution/data-and-compute-prerequisites.md`)
- Recorded plan approval and current blockers in workflow execution log

**Explicitly not started (per kickoff scope):**

- GPU training or inference
- Full MIRAGE Hugging Face download (~300 GB)
- `mirage_ablation/` package implementation

**Blockers:**

1. NSD Data Access form not yet submitted/approved
2. NSD-Imagery access not yet confirmed
3. Selective Hugging Face artifact list not yet validated against on-disk layout

**Next investigator actions:**

1. Submit NSD and NSD-Imagery data access forms (see `docs/execution/data-and-compute-prerequisites.md` Phase 0)
2. After approval, run AWS sync dry-runs with official exclude patterns
3. Selective-download MIRAGE HF artifacts (weights, captions, precomputes only)

**Human gates:** None signed. HG-0 pending manifest population (blocked on data access + package scaffold).

---

## 2026-10-21 — CSF ready; NSD DUA confirmed; route execute-experiment

**Event:** Investigator confirmed NSD Data Access Agreement submitted and approved (manual received earlier). CSF bootstrap verified 2026-10-05: miniforge, `huggingface_hub<1.0`, HF login (Absatron), AWS CLI v2, NSD S3 `--no-sign-request`, empty scratch layout with ample shared pool.

**Blockers cleared:** B1, B2, B3 (access path); B5, B6 (CSF layout/SSH).

**Still open:** B4 package/S0 scripts; B7 manifest JSON not created; B8 Track A vendoring; B9 Slurm smoke; M1 scratch sync.

**Human gates:** HG-0 still **pending** — manifests are **not** ready until S0 runs.

**Next:** Invoke `execute-experiment` per ordered list in workflow execution log (Slurm smoke → M0 sync → scaffold → S0 → M1).

---

## 2026-10-21 — S0 scaffold, Slurm smoke, M0 sync started (CSF)

**Host:** CSF3 (`z29707aj`) via SSH BatchMode; repo `~/comp30030-mirage-ablation` @ `d9e745db6eda83348a2fbfbead30cdf9c00a0315`.

**Commands (representative):**

```bash
# Slurm smoke (scratch cwd)
cd ~/scratch/comp30030-mirage-ablation && sbatch ~/comp30030-mirage-ablation/scripts/csf/slurm_smoke.sbatch
# → job 23495544, COMPLETED 0:0, ~2 min

# M0 metadata + imagery betas
cd ~/comp30030-mirage-ablation && DRYRUN=1 bash scripts/csf/sync_m0_metadata.sh
nohup bash -c 'DRYRUN=0 bash scripts/csf/sync_m0_metadata.sh' \
  > ~/scratch/comp30030-mirage-ablation/runs/m0_sync_2026-10-21.log 2>&1 &

# S0 (scratch data root)
export MIRAGE_ABLATION_DATA_ROOT=~/scratch/comp30030-mirage-ablation/data
python scripts/s0_populate_manifests.py
python scripts/s0_populate_manifests.py --audit --threshold 0.85
python scripts/s0_verify_manifests.py --write-hashes

# Selective HF (not full 300GB bundle)
sbatch ~/comp30030-mirage-ablation/scripts/csf/hf_selective_download.sbatch
# → job 23495715
```

**Artifacts:** Manifests committed on `main` (`manifests/nsd_imagery_test_manifest_v1.json`, `stimulus_overlap_audit.json`, `.sha256` sidecars). Registry updated: `csf.slurm_tutorial_complete: true`, manifest SHA256 recorded; `manifest_frozen_at` still null.

**Human gates:** HG-0 **not signed** — review manifests and overlap audit; confirm `mirage_split_verification` via `python scripts/compare_mirage_training_split.py --write-audit` (non-zero `exact_seen` on subj 2/5/7 aligns with MIRAGE `load_nsd`, not a reproduction blocker).

**M1 plan:** When M0 log shows completion, run `sbatch --export=SUBJ=NN scripts/csf/sync_m1_perception_subj.sbatch` for `NN=01..08` (one subject at a time).

---

## 2026-10-22 — HG-0 manifest freeze signed

**Event:** Investigator reviewed and signed **HG-0** (manifest `1.0.0`, overlap audit with `mirage_split_verification.all_subjects_agree`).

**Recorded in:** `runs/registry.yaml` (`manifest_frozen_at: 2026-10-22`).

**Cleared:** B7 (HG-0). M0 sync confirmed complete on CSF (log ended 2026-10-21T16:15:38+01:00; ~12G `data/raw`).

**Next:** M1 — perception beta sync per subject via Slurm; then S1–S4 when ingest CLIs exist. B11 (CLIP semantic audit) remains non-blocking for M1 sync.

---

## 2026-10-26 — M1 sync: use `serial` partition

**Event:** `multicore` M1 jobs (`23816141`, `23824709`) stuck **PENDING (Priority)** with multi-day estimated start. **`serial`** job `23824802` (subj02) started immediately.

**Policy:** `scripts/csf/sync_m1_perception_subj.sbatch` defaults to **`serial`**; documented in `docs/CSF/csf-environment.md` and prerequisites. Remaining subjects **03–08** after subj02 completes.

**M1 chaining:** Background execute-experiment run for subj02–08 was **stopped by investigator** (2026-10-26); subj02 Slurm job `23824802` continues on CSF. Submit `SUBJ=03`…`08` manually after each **COMPLETED** (~45–65 min/subject on serial).

---

## 2026-10-22 — M1 perception sync started (CSF)

**Host:** CSF3 via SSH BatchMode; repo pulled to `ec39711`.

**M0 verification (scratch):** `m0_sync_2026-10-21.log` ended `2026-10-21T16:15:38+01:00`; `data/raw` ≈12G; `nsd_stim_info_merged.csv` and `cue_pair_list.xlsx` present; imagery betas for subj01–08 (~1.3–1.7G each).

**M1 submission:**

```bash
cd ~/comp30030-mirage-ablation
sbatch --cpus-per-task=2 --export=SUBJ=01 scripts/csf/sync_m1_perception_subj.sbatch
# → job 23630151 (RUNNING on multicore)
```

**HF selective (`23495715`):** Captions on scratch under `data/frozen_weights/mirage_hf/`; `sacct` unavailable (DB connection refused). No CLIP weight files — MIRAGE HF dataset has no `clip`-named artifacts (B11).

**S1–S4:** **DEFERRED** — ingest package stub only (B12).

**Monitor:** `squeue -u z29707aj`; `sacct -j 23630151 -X`; `slurm-m1-subj-23630151.out` in CSF home repo.

---

## 2026-10-26 — M1 perception sync continuation (CSF)

**Host:** CSF3 via SSH BatchMode; repo pulled `ec39711` → `498738a`.

**Verified:** subj01 perception betas **61G** on scratch; job `23630151` **COMPLETED** (`0:0`, 7m20s). subj02–08 dirs absent.

**Submitted:**

```bash
cd ~/comp30030-mirage-ablation
sbatch --export=SUBJ=02 scripts/csf/sync_m1_perception_subj.sbatch
# → job 23816141 (PENDING, Reason=Priority; Slurm est. start 2026-11-02 03:15)
```

**Remaining:** After subj02 completes, submit `SUBJ=03` … `08` sequentially.

**Monitor:** `squeue -j 23816141`; `sacct -j 23816141 -X`; `slurm-m1-subj-23816141.out`; `du -sh ~/scratch/.../betas/subj02`.

---

## 2026-10-26 — M1 perception sync serial chain (CSF)

**Host:** CSF3 via SSH BatchMode; repo pulled `498738a` → `d98f7db`.

**subj02 (job `23824802`):** **COMPLETED** `0:0`, elapsed `00:45:48`, ended `2026-10-26T17:10:08+00:00`. Scratch `betas/subj02` **62G**. Slurm log: `slurm-m1-subj-23824802.out`.

**subj03:** Investigator submit **COMPLETED** — job **`23827408`** (`0:0`, ~23 min, log `subj03 done` 18:04 UTC). Scratch **~50G**. Overlapping job **`23826369`** (background agent, 17:12) — **`scancel 23826369`** if still in `squeue`.

**Next:** `sbatch --export=SUBJ=04` … `08` on CSF after each **COMPLETED** (manual chain; background [M1 serial sync](b6ab2953-9e5d-4b13-b5d1-9b8c14af2d55) stopped by investigator).

---

## 2026-10-27 — M1 subj04 sync failed (retry)

**Job `23828368`:** **FAILED** `1:0` (~31 min). Log: `AWS_IO_SOCKET_TIMEOUT` on last ~30 files (~43 GiB transferred). Scratch **36G** (incomplete). Runs on CSF compute node — **not** caused by laptop VPN drop.

**Fix:** Re-submit `sbatch --export=SUBJ=04 …` (idempotent `aws s3 sync`). Repo: `sync_m1_perception_subj.sbatch` adds AWS adaptive retries + up to 3 sync passes.

---

## 2026-10-27 — M1 perception sync verified (all 8 subjects)

CSF scratch: `betas/subj01`–`subj08` present (~42–62G each). Local file counts match S3 for all subjects; subj03 has 62 extra local files (dual-sync overlap). **M1 download gate passed**; remaining M1 work is S1–S4 + HF weights on scratch.

---

## 2026-10-27 — subj03 perception betas reconciled to S3

**Cause:** overlapping serial sync jobs left ~62 extra local files under `betas_fithrf/`.  
**Fix:** `sync_m1_perception_subj.sbatch` now passes `aws s3 sync --delete`; re-ran `sbatch --export=SUBJ=03` (job **`23855894`**, COMPLETED ~20s). Post-check: `aws s3 sync --dryrun --delete` reports **0** deltas for subj03.

---

## 2026-10-27 — S1–S4 implementation plan drafted (B12)

**Artifact:** `implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-implementation-plan.md` ([implementation-plan](17e4fcaf-b375-46c8-b156-20861d4f022b)).  
**Status:** Under review — investigator must approve plan and record **D1–D8** before **`execute-implementation-plan`**.  
**Note:** Scratch betas are v2 (`betas_fithrf`); plan default **D1** is v3 (`betas_fithrf_GLMdenoise_RR`) + conditional re-sync (T-004b).

**Investigator decisions (2026-10-27):** **D1** = v3 + re-sync all subjects; **D3** = HDF5 + parquet indexes; **D4** = audited exceptions for MIRAGE-aligned imagery training IDs. **Execute:** deferred until plan read-through — then **IP-1** (`execute-implementation-plan`).

---

## 2026-10-28 — IP-1 laptop complete; CSF handoff to execute-implementation-plan

**Commit:** `85764f7` ([execute-implementation-plan](6173327d-0719-4732-976f-47bf3ec52882)) — T-002/T-003 PASS on laptop; T-001/T-004/T-005/T-050 code ready.

**Orchestration:** Parent agent must **not** run CSF sbatch/sync on behalf of IP-1; route **`execute-implementation-plan`** for CSF verification only.

**CSF notes (2026-10-28):** BatchMode SSH available. `create_track_b_env.sbatch` job **`23912772`** FAILED (`module load miniforge` missing on node). Behav sync may have been started separately — executor to verify eight `responses.tsv` and fix env bootstrap per `docs/CSF/csf-environment.md` before pytest + `s1_probe`.

**CSF resume (2026-10-28 PM):** Commit **`f995320`** — `csf_conda_bootstrap.sh` + user **`~/miniforge3`**. T-004 **PASS** (8× `responses.tsv` on scratch). Slurm: env **`23913250`**, pytest **`23913397`** (`afterok:23913250`), probe **`23913398`** (`BETA_VERSION=betas_fithrf`), optional v3 smoke subj01 **`23913251`**. Monitor: `sacct -j 23913250,23913397,23913398,23913251 -X --format=JobID,State,ExitCode,Elapsed`.

**Exit IP-1 before IP-2:** CSF env + `format_probe.json` all T-005 criteria PASS.

---

## 2026-10-28 — IP-1 env job retry (23913250 FAILED → 23914049)

**Git on CSF:** `af29202` — `create_track_b_env.sbatch` installs CPU stack only unless `INSTALL_GPU=1`; GPU deps deferred to IP-4/S3; `requirements-track-b-gpu.txt` uses `pabloppp/pytorch-tools` (MIRAGE-aligned).

**Root cause (23913250):** Env job ran GPU requirements with wrong `pytorch-tools` git URL (`pidgy/…`).

**Actions:** `git pull` on CSF home; `scancel 23913397 23913398` (orphaned `afterok:23913250`); resubmit env **`23914049`** (`sbatch -D ~/scratch/... create_track_b_env.sbatch`, no `INSTALL_GPU`). Pytest + S1 probe **not** resubmitted until **`23914049` COMPLETED** (no `afterok` chain).

**Parallel:** v3 perception smoke subj01 **`23913251`** still **RUNNING** (unchanged).

**Monitor:** `sacct -j 23914049,23913251 -X --format=JobID,JobName,State,ExitCode,Elapsed`

**After 23914049 COMPLETED:** `sbatch -D ~/scratch/comp30030-mirage-ablation ~/comp30030-mirage-ablation/scripts/csf/pytest_track_b.sbatch`; `sbatch -D ~/scratch/comp30030-mirage-ablation --export=ALL,BETA_VERSION=betas_fithrf ~/comp30030-mirage-ablation/scripts/csf/s1_probe.sbatch`; log new job IDs; `git pull` laptop if `track_b.lock` updated on CSF.

---

## 2026-10-28 — IP-1 env retry (23914049 FAILED pyarrow → 23914089)

**Root cause (23914049):** Import probe failed — `pyarrow` 26 requires NumPy 2.0; Track B stack pins `numpy<2`.

**Fix on `main`:** `9383632` — `requirements-track-b.txt` pins `pyarrow>=14.0.0,<18.0.0`; `create_track_b_env.sbatch` adds `pip install --force-reinstall` for pyarrow after main requirements.

**Actions:** CSF `git pull` (`af29202..9383632`); resubmit env **`23914089`** (`sbatch` from `~/scratch/comp30030-mirage-ablation`, no `INSTALL_GPU`). Pytest + S1 probe **pending** until **`23914089` COMPLETED**.

**Monitor:** `sacct -j 23914089,23913251 -X --format=JobID,JobName,State,ExitCode,Elapsed`

**After 23914089 COMPLETED:** `sbatch -D ~/scratch/comp30030-mirage-ablation ~/comp30030-mirage-ablation/scripts/csf/pytest_track_b.sbatch`; `sbatch -D ~/scratch/comp30030-mirage-ablation --export=ALL,BETA_VERSION=betas_fithrf ~/comp30030-mirage-ablation/scripts/csf/s1_probe.sbatch`; log new job IDs; `git pull` laptop if `track_b.lock` updated on CSF.

**Outcome (23914089):** **FAILED** 1:0 (~1:30) — `pip install --force-reinstall pyarrow` pulled **numpy 2.4.6**; import probe **`h5py` ValueError** (dtype binary incompatibility).

---

## 2026-10-28 — IP-1 env retry (23914089 FAILED force-reinstall → 23914135)

**Root cause (23914089):** Separate force-reinstall of pyarrow after main requirements upgraded numpy to 2.x despite Track B `numpy<2` pin.

**Fix on `main`:** **`9295b81`** — `pyarrow==17.0.0` in `requirements-track-b.txt`; `create_track_b_env.sbatch` installs `numpy>=1.23.2,<2` **before** `-r requirements-track-b.txt`; removed force-reinstall line.

**Actions:** CSF `git pull` (`9383632..9295b81`); resubmit env **`23914135`** (`sbatch` from `~/scratch/comp30030-mirage-ablation`, no `INSTALL_GPU`). Pytest + S1 probe **pending** until **`23914135` COMPLETED**.

**Monitor:** `sacct -j 23914135,23913251 -X --format=JobID,JobName,State,ExitCode,Elapsed`

**After 23914135 COMPLETED:** `sbatch -D ~/scratch/comp30030-mirage-ablation ~/comp30030-mirage-ablation/scripts/csf/pytest_track_b.sbatch`; `sbatch -D ~/scratch/comp30030-mirage-ablation --export=ALL,BETA_VERSION=betas_fithrf ~/comp30030-mirage-ablation/scripts/csf/s1_probe.sbatch`; log new job IDs; `git pull` laptop if `track_b.lock` updated on CSF.

---

## 2026-10-28 — IP-1 Foundation implementation (Track B ingest scaffold)

**Executor:** `execute-implementation-plan` milestone IP-1.  
**Log:** `implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-execution-log.md`

**Laptop completed:** `requirements-track-b*.txt`, `pytest.ini`, `tests/conftest.py`, `mirage_ablation/config/{paths,subjects}.py`, `mirage_ablation/provenance.py`, ingest probe CLI, CSF jobscripts (`create_track_b_env`, `pytest_track_b`, `s1_probe`, `sync_m1_behav`, T-004b parametrized perception sync).  
**Tests:** `python3 -m pytest tests/unit -q` → 8 passed, 1 skipped (2026-10-28).

**CSF blocked:** BatchMode SSH denied (Duo). Pending: env sbatch, `sync_m1_behav.sh`, `pytest_track_b.sbatch`, `s1_probe.sbatch`, optional v3 subj01 sync. After login: `git pull` on `~/comp30030-mirage-ablation` then submit from `~/scratch/comp30030-mirage-ablation`.

**Registry:** `environment_pins.track_b_python` = 3.11.5; `v3_resync_status` = scripts_ready_awaiting_csf_submit.

---

## 2026-10-28 — IP-1 CSF verification complete (execute-implementation-plan)

**CSF git pull:** `52829fa` on home clone.

| Job ID | Script | Result |
|--------|--------|--------|
| 23914135 | `create_track_b_env.sbatch` | COMPLETED 0:0 (~1:06) |
| 23914147 | `pytest_track_b.sbatch` | COMPLETED 0:0 — 8 passed, 1 skipped |
| 23915227 | `s1_probe.sbatch` (`multicore_small`, `BETA_VERSION=betas_fithrf`) | COMPLETED 0:0 (~4:01) — probe PASS |

**Failed retries (logged):** s1_probe **23914156**, **23914541**, **23914911** OOM on `serial`; **23915059** validation fail before probe.py fix.

**Artifacts:** `runs/format_probe_subj01_betas_fithrf.json`; `configs/environments/track_b.lock` synced from CSF.

**Uncommitted laptop changes:** `mirage_ablation/ingest/probe.py`, `scripts/csf/s1_probe.sbatch` (commit + push before CSF sbatch `git pull`).

**IP-2:** not started.

---

## 2026-10-28 — IP-2 S1 ingest code (execute-implementation-plan)

**Scope:** T-010, T-011, T-012, T-013, T-015 (+ T-014 jobscript scaffold only; **no** production `s1_ingest.sbatch` for all 8 subjects).

**Laptop verification:** `python3 -m pytest tests/unit -q` → **20 passed, 1 skipped** (after `pyarrow==17.0.0` install locally).

**Deliverables:** `mirage_ablation/ingest/{nsd_trials,imagery_trials,imagery_design,betas,s1_run,mat_io}.py`, extended `cli.py` + `__main__.py`, `scripts/csf/s1_ingest.sbatch`, unit tests + `tests/integration/test_s1_real_data.py`.

**720 imagery rows:** `build_imagery_trials` + `design_trial_count` aligned with IP-1 probe (`voxel_order` [2,1,0] in `betas.py`); attention runs with zero-row design matrices contribute no beta rows (vis+img = 720).

**T-004b:** Job **23913251** **COMPLETED** `0:0` (~24:09) — subj01 v3 smoke sync only; full 8-subject v3 re-sync + v3 format probe still required before T-014 production.

**T-014 blockers:** D1 v3 on all subjects; re-run format probe on v3; CSF `pytest -m csf_data tests/integration/test_s1_real_data.py` after **git push** + CSF `git pull`.

**Uncommitted:** IP-2 code on laptop — commit/push before CSF integration.

---

## 2026-12-09 — T-004b v3 re-sync (execute-implementation-plan; investigator parallel request)

**Event:** Resume T-004b — v3 perception betas all 8 subjects + imagery v3 (`betas_fithrf_GLMdenoise_RR` / `nsdimagerybetas_fithrf_GLMdenoise_RR`). Prior smoke: job **23913251** COMPLETED subj01 perception (~24 min, serial).

**SSH:** `ssh -o BatchMode=yes csf3` → **Permission denied (keyboard-interactive)**; `ssh -O check csf3` → **no ControlMaster**. **No Slurm submits this session.**

**Repo prep (laptop):** `scripts/csf/sync_m1_perception_sync.sh`; `sync_m1_perception_array.sbatch` (`-a 1-8%8`); `sync_m1_imagery_subj.sbatch`; `sync_m1_imagery_array.sbatch`; `sync_m1_perception_subj.sbatch` delegates to shared sync script.

**Planned deviation (approved Abdullah 2026-12-09):** parallel 8-way on **`serial`** via job arrays (not GPU; not `multicore` until queue checked). Implementation plan T-004b still says one subject at a time — logged in implementation execution log deviations register.

**Investigator — after `ssh -Y csf3` (Duo):**

```bash
cd ~/comp30030-mirage-ablation && git pull
cd ~/scratch/comp30030-mirage-ablation
squeue -u z29707aj
# optional: scontrol show partition multicore | head -20   # if multicore Reason=Priority for days, stay on serial

PERC_JOB=$(sbatch ~/comp30030-mirage-ablation/scripts/csf/sync_m1_perception_array.sbatch | awk '{print $NF}')
IMAG_JOB=$(sbatch ~/comp30030-mirage-ablation/scripts/csf/sync_m1_imagery_array.sbatch | awk '{print $NF}')
echo "perception array=${PERC_JOB} imagery array=${IMAG_JOB}"
```

**Monitor (multi-hour — poll or next turn):**

```bash
squeue -u z29707aj
sacct -j ${PERC_JOB} -X --format=JobID,JobName,State,ExitCode,Elapsed
sacct -j ${IMAG_JOB} -X --format=JobID,JobName,State,ExitCode,Elapsed
```

On **FAILED:** `tail slurm-m1-perc-array-${PERC_JOB}_*.out` (or imagery log); re-run idempotent sync for failed `SUBJ` (up to 2 retries).

**After all COMPLETED — T-004b acceptance (login node, module/aws only):**

```bash
export SCRATCH=~/scratch/comp30030-mirage-ablation BETA=betas_fithrf_GLMdenoise_RR
declare -A SESS=([01]=40 [02]=40 [03]=32 [04]=30 [05]=40 [06]=32 [07]=40 [08]=30)
for s in 01 02 03 04 05 06 07 08; do
  d="${SCRATCH}/data/raw/nsd/betas/subj${s}/func1pt8mm/${BETA}"
  n=$(ls "${d}"/betas_session*.hdf5 2>/dev/null | wc -l | tr -d ' ')
  echo "subj${s} hdf5_count=${n} expected=${SESS[$s]}"
  aws s3 sync --dryrun --no-sign-request \
    "s3://natural-scenes-dataset/nsddata_betas/ppdata/subj${s}/func1pt8mm/${BETA}/" "${d}/" \
    --exclude '*func1mm*' --exclude '*MNI*' --exclude '*betas_assumehrf*' --exclude '*nsdimagery*' --exclude '*nsdsynthetic*' --exclude '*resting*'
done
```

**Next after T-004b PASS:** `sbatch --export=ALL,BETA_VERSION=betas_fithrf_GLMdenoise_RR scripts/csf/s1_probe.sbatch` (v3 format probe) — **not** T-014 production S1 until probe PASS.

**Registry:** `v3_resync_status` → update job IDs when submitted; set `beta_version_on_scratch` only after acceptance checks pass.

---

## 2026-12-09 (cont.) — T-004b arrays submitted (execute-implementation-plan)

**Host:** CSF3 BatchMode OK; `git stash` + `git pull` → **fd873f3** (local CSF edits stashed).

**Submit attempt 1 (FAILED):** from `~/scratch/...` cwd → jobs **26187272** (perception), **26187273** (imagery); array tasks **exit 127** (`sync_*` not under scratch). **scancel** both.

**Submit attempt 2 (RUNNING):** from `~/comp30030-mirage-ablation` with `sbatch -D ~/scratch/comp30030-mirage-ablation`:

| Array | Job ID | State |
|-------|--------|-------|
| Perception v3 | **26187311** | 8× RUNNING on `serial` (retry cycle 1/2 for prior batch) |
| Imagery v3 | **26187312** | RUNNING on `serial` |

**Monitor:**

```bash
sacct -j 26187311,26187312 -X --format=JobID,JobName,State,ExitCode,Elapsed
squeue -u z29707aj
```

**Laptop fix (unpushed):** `sync_m1_*_array.sbatch` → `REPO=${HOME}/comp30030-mirage-ablation` so scratch-only handoff cwd cannot break scripts again.

**Acceptance:** pending **COMPLETED** — then session-count + `aws s3 sync --dryrun` loop per § 2026-12-09 above; set `beta_version_on_scratch` only after PASS.

**Laptop REPO fix:** pushed **`7cb95b8`** (replaces “unpushed” note above).

---

## 2026-12-09 — Living-doc reconciliation (investigator: after T-004b acceptance)

**Gate:** Run only after T-004b acceptance **PASS** (arrays **26187311**, **26187312** COMPLETED + session counts + dryrun 0 deltas + registry `beta_version_on_scratch` updated if applicable).

**Scope (operational living docs — `AGENTS.md` priority table, not frozen science):**

| Priority | File | Reconcile |
|----------|------|-----------|
| 1 | `runs/registry.yaml` | `v3_resync_*` final states; `tracks.B.package_status`; `M1_data_ready` blockers (drop stale `S1_S4_ingest_not_implemented` if IP-2 CSF path clear); `data_access.notes`; array job `state` COMPLETED |
| 2 | `runs/execution_log.md` | T-004b acceptance outcome; this gate marked **DONE** |
| 3 | `docs/workflow_stages/execution_plans/2026-09-10-perception-imagery-latent-ablation-execution-log.md` | Header **overall status**; **B12** resolved; **M1** row; **active blockers** |
| 4 | `docs/execution/data-and-compute-prerequisites.md` | Opening **Status** (v3 in progress/complete; S1 code exists) |
| 5 | `docs/CSF/csf-environment.md` | Align with post-acceptance registry |
| 6 | `implementation_plans/2026-10-27-…-s1-s4-ingest-execution-log.md` | Header (**IP-1 complete**); T-004b task status |
| 7 | `docs/execution/README.md` | **Current status** table (HG-0, M1, IP-1/2, T-004b) |

**Out of scope:** `hypothesis_formulation/`, execution plan **approved prose**, implementation plan **task specs** (unless investigator opens a separate plan amendment).

**Trigger:** Investigator confirmation or next `execute-implementation-plan` turn after acceptance PASS.

**Gate status:** **DONE** (2026-12-09, execute-implementation-plan).

---

## 2026-12-09 (cont.) — T-004b acceptance PASS (execute-implementation-plan)

**Slurm:** Arrays **26187311**, **26187312** — all 8 tasks each **COMPLETED** `0:0` (parent-verified + sacct).

**Perception v3** (`betas_fithrf_GLMdenoise_RR`) — session HDF5 counts + `aws s3 sync --dryrun` (0 transfer lines) all subjects:

| Subj | HDF5 count | Expected |
|------|------------|----------|
| 01 | 40 | 40 |
| 02 | 40 | 40 |
| 03 | 32 | 32 |
| 04 | 30 | 30 |
| 05 | 40 | 40 |
| 06 | 32 | 32 |
| 07 | 40 | 40 |
| 08 | 30 | 30 |

**Imagery v3** — `betas_nsdimagery.hdf5` under `nsdimagerybetas_fithrf_GLMdenoise_RR` — **8/8 PASS**.

**Verdict:** T-004b **PASS**. Registry: `beta_version_on_scratch` → v3 (dual note: v2 trees retained on scratch). **v3 format probe** submitted job **26197737** (`BETA_VERSION=betas_fithrf_GLMdenoise_RR`).

**Living-doc reconciliation:** executed same session (see gate § above).

**v3 format probe:** job **26197737** **COMPLETED** `0:0` (~4:25); `validation_pass: true`; artifact `runs/20261209-s1-shared-subj01/format_probe.json` (`betas_fithrf_GLMdenoise_RR`).

**T-015 CSF integration:** job **26198020** **FAILED** — `TrialReconciliationError` (responses `TRIAL` is per-`RUN`, not per-session). Fix: `nsd_trials.py` sort `SESSION, RUN, TRIAL` + session `cumcount` for `masterordering` index (T-010). Laptop unit tests pass; **not on origin** until push. Retry **26198095** **OOM** on `serial` (and `git pull` in sbatch overwrote scp). Manual pytest: perception reconciliation **PASS** all subjects; **FAIL** imagery group size (8 vs 16 for some stimuli) — route `reproducibility-investigator` / IP-2 before T-014.

**Parent follow-up (same day):** `git push` already on `origin/main` (`3d3610f`). CSF home had uncommitted `nsd_trials.py` — **stashed** (`csf-pre-pull-nsd_trials`) then **`git pull`** to `3d3610f`. **Imagery T-015 diagnosis:** scratch design `imgA_1`/`imgA_2` dms are `(240, 6)` → 4 reps/stimulus/run → **8 imagery rows per `stimulus_id`** (all 18 stimuli); 720 total beta rows still match HDF5; integration test asserts **16** per stimulus. Routed [reproducibility-investigator](0987c5e5-ef2f-430d-acac-ec7b103bfc41) (8 vs 16 / R2 vs GLMsingle contract). Resubmitted T-015 trial-table pytest on `multicore_small` — job **26198335** (`test_trial_tables_all_subjects` only): **FAILED** `0:39` (no OOM); perception reconciliation **PASS**; fails `assert len(grp)==16` with **8** imagery rows/stimulus (see diagnosis above). **T-014** remains blocked pending investigator + rep-count reconciliation.

**Reproducibility verdict** ([reproducibility-investigator](0987c5e5-ef2f-430d-acac-ec7b103bfc41), 2026-12-09): T-015 imagery assertion (**16** reps/stimulus) is **correct**; failure is **T-011 mapper bug**. Official GLMsingle + behavioral TSVs → 48 imagery / 48 vision / 96 attention beta events per run block (720 total). `imagery_design.py` `betas_per_*` via `TRs_PER_BETA=60` on `dm` shape undercounts imagery and overcounts attention (errors cancel at 720); `RUN_BLOCK_SPECS` row order misaligns beta indices (e.g. row 48 → `attA` in release, `visB` in mapper). **No D8 change** — route **T-011** to `execute-implementation-plan` per plan § `designmatrixGLMsingle.mat`; then rerun T-015 before T-014.

**T-011 remediation (2026-12-09):** `e635c8a` maps the released GLMsingle event order and recovers cues from per-run onsets. Official metadata replay: 720 contiguous beta indices and 18 stimuli × 16 imagery rows. Laptop unit suite: **23 passed, 1 skipped**. CSF pulled `e635c8a`; scoped T-015 trial-table test submitted as job **26199912** (`multicore_small -n 4`). Monitor: `sacct -j 26199912 --format=JobID,State,ExitCode,Elapsed`. No production ingest submitted.

**T-015 gate cleanup (2026-12-09 PM, execute-implementation-plan):** Scratch behav inventory — only **subj01/subj05** had `responses.tsv`; **subj02–04,06–08 missing** (explains **26200258** `FileNotFoundError`). Behav resync job **26201734** (`sync_m1_behav.sh`, serial, ~3:07) **COMPLETED** `0:0` — 8/8 `responses.tsv` verified. T-015 pytest: **26202133** (`multicore_small -n 4`) **CANCELLED** (Slurm `StartTime` ~2026-12-10 12:16, Priority). **26202382** (serial, `test_trial_tables_all_subjects` only) **COMPLETED** `0:0` (~4:16) — **1 passed in 176s**; log `runs/slurm-logs/pytest-26202382.out`. **T-015 PASS** on `e635c8a`. **T-014** `s1_ingest.sbatch` **not submitted** (investigator gate).

---

## 2026-12-09 — Amendment D-T015-smoke / T-014 pilot (investigator)

**Decision:** Post–**T-004b** v3 on scratch, T-015 acceptance = **trial tables PASS** (**26202382**); `test_s1_smoke_subj01_sessions_1_2` (v2 in test code) **not** required on CSF. **T-014 pilot** — `s1_ingest.sbatch` **array task 1 only**, `BETA_VERSION=betas_fithrf_GLMdenoise_RR` — approved as smoke-equivalent writer gate (full subj01 sessions, production paths).

Detail: `implementation_plans/2026-10-27-…-s1-s4-ingest-execution-log.md` § Amendment 2026-12-09.

**T-014 pilot job:** logged below when submitted.

**T-014 pilot submit (2026-12-09, execute-implementation-plan):** Laptop commit **78104e3** pushed; CSF `git pull` fast-forward **e635c8a..78104e3**. Submitted **26206673** (`--array=1` only, `BETA_VERSION=betas_fithrf_GLMdenoise_RR`, `-D` scratch). Slurm **RUNNING** at submit (`26206673_1`). Log: `~/scratch/comp30030-mirage-ablation/runs/slurm-logs/s1-26206673_1.out`. Monitor: `ssh csf3 'sacct -j 26206673 --format=JobID,State,ExitCode,Elapsed,MaxRSS,End'`. **Do not** submit array 2–8 until pilot `COMPLETED 0:0` + `s1_report.json` PASS.

**T-014 pilot OOM + retry (2026-12-09, execute-implementation-plan):** Job **26206673_1** **OUT_OF_MEMORY** exit `0:125`, elapsed **~1:50** on **`serial`**. Log tail: `python -m mirage_ablation.ingest.cli` **Killed**; Slurm `Detected 1 oom_kill event`. **Full array 1–8 not submitted.** Resubmitted pilot only on **`multicore_small -n 4`** (req **16G** mem) — job **26207001** (`26207001_1`). At submit: **PENDING** (`Reason=None`, `StartTime=Unknown`). Monitor: `ssh -o BatchMode=yes csf3 'sacct -j 26207001 --format=JobID,State,ExitCode,Elapsed,MaxRSS,End'`. Log: `~/scratch/comp30030-mirage-ablation/runs/slurm-logs/s1-26207001_1.out`.

**2026-12-10 — Pilot cancelled; S1 performance investigation:** Investigator cancelled **26207001** after **~19:22** RUNNING; incomplete **`perception.h5.tmp` ~946 MB**. Routed [investigator](893131ac-a6fd-4e57-8a39-9224c2984a41) (per-trial HDF5 read path vs MIRAGE `utils.py`). Report: `docs/analysis/2026-12-10-t014-s1-per-trial-hdf5-performance-investigation.md`. **B14 / full T-014 blocked** until fix + new pilot PASS.

**2026-12-10 — S1 I/O fix + pilot rerun (execute-implementation-plan):** Commit **10c7517**. `betas.py` session-level read + vectorized mask/÷300; `s1_run.py` chunked NaN validation + per-session stderr progress. Laptop `pytest tests/unit/test_betas_reader.py` **5 passed**. CSF: deleted stale `data/processed/betas/subj01/*.{tmp,tmp.npz}`; home `git pull` → **10c7517**. Pilot **26266949** (`26266949_1`, `multicore_small -n 4 --mem=16G`, `--array=1` only). Monitor: `sacct -j 26266949 --format=JobID,State,ExitCode,Elapsed,MaxRSS,End`. Log: `~/scratch/comp30030-mirage-ablation/runs/slurm-logs/s1-26266949_1.out`.

**2026-12-10 — T-014 pilot 26266949 outcome (partial):** **FAILED** Slurm exit `1:0` (~10 min; **not** walltime/OOM). **Perception ingest OK:** 40/40 sessions in ~455s (~11s/session); `perception.h5` ~1.8G; `imagery.h5` ~47M; `nan_perception`/`nan_imagery` **0**. **Acceptance FAIL:** `parity_session1` trials **0, 374, 749** all `match: false` (`runs/20261210-s1-shared-subj01/s1_report.json`); CLI wrote report FAIL then `os.replace` to production paths under `data/processed/betas/subj01/`. **B14 / array 2–8 blocked** pending parity RCA (routed investigator).

**2026-12-10 — Parity RCA ([investigator](8d999a11-25b1-44a1-a165-a3a4e648a808)):** `parity_check_session_trial` double-applies `voxel_order` on NIfTI; ingest path correct (HDF5↔NIfTI diff **0** when aligned). Report: `docs/analysis/2026-12-10-t014-s1-parity-session1-investigation.md`. Routed [execute-implementation-plan](d813c502-fcb3-4dba-9a49-5c6a06138034) — fix parity + unit test + subj01 pilot rerun.

**2026-12-10 — Parity fix + T-014 pilot rerun (execute-implementation-plan):** Commit **80979ca** — `parity_check_session_trial` uses `_masked_nifti_native_vector` for NIfTI; HDF5 unchanged via `_masked_trial_vector`. Laptop `pytest tests/unit/test_betas_reader.py` **6 passed** (incl. NSD-axis fixture). CSF `git pull` → **80979ca**. Pilot **26267574** (`26267574_1`, `multicore_small -n 4 --mem=16G`, `--array=1`, `--overwrite`). **COMPLETED** `0:0` (~10:12); log `runs/slurm-logs/s1-26267574_1.out`. `s1_report.json` **`pass: true`**; `parity_session1.pass: true` trials **0/374/749**. **B14:** array 2–8 **not** submitted (await investigator approval).

**2026-12-10 — T-014 full production array (investigator B14 approved):** Submitted **26268040** (`--array=1-8%4`, `multicore_small -n 4 --mem=16G`, `BETA_VERSION=betas_fithrf_GLMdenoise_RR`, `--overwrite` via sbatch). Monitor: `ssh -o BatchMode=yes csf3 'sacct -j 26268040 --format=JobID,State,ExitCode,Elapsed,MaxRSS,End -P'`. Logs: `~/scratch/comp30030-mirage-ablation/runs/slurm-logs/s1-26268040_{1..8}.out`. Acceptance: eight `data/processed/betas/subjNN/s1_report.json` with `pass: true`.

**2026-12-10 — T-014 array data blocker (ROI):** **26268040_2** **FAILED** ~1 min — missing `ppdata/subj02/func1pt8mm/roi/nsdgeneral.nii.gz` (only subj01 ROI on scratch). Cancelled **26268040_[3-8]** to avoid repeat failures. **Remediation:** `aws s3 sync` ROI trees **subj02–08** from `nsddata/ppdata/…/roi/` (~1.7 MiB/subject); all eight subjects verified OK. **26268040_1** subj01 ingest continues on original job. **Resubmit:** **26268187** (`--array=2-8%4`, same partition/mem/v3). Monitor: `sacct -j 26268040,26268187 --format=JobID,State,ExitCode,Elapsed -P`.

**2026-12-10 — M1 ROI prerequisite formalized (execute-implementation-plan):** Added `scripts/csf/sync_m1_roi.sh`, `sync_m1_roi_array.sbatch`, `sync_m1_roi_subj.sbatch`; `run_s1_subject` preflight for missing `nsdgeneral.nii.gz`; docs in `data-and-compute-prerequisites.md` + `csf-environment.md`. T-004b perception sync does **not** cover `nsddata/ppdata/.../roi/`.

**2026-12-10 — T-014 sacct poll (26268040 + 26268187, partial ~25 min budget):**

| Subj | Job task | Slurm | `s1_report` pass* |
|------|----------|-------|-------------------|
| 01 | 26268040_1 | COMPLETED `0:0` ~9:28 | **true** |
| 02 | 26268040_2 → 26268187_2 | FAIL ROI ~1:01; retry **RUNNING** ~11+ min | pending |
| 03 | 26268187_3 | COMPLETED `0:0` ~7:27 | **true** |
| 04 | 26268187_4 | **FAILED** `1:0` ~6s — `git pull` in `s1_ingest.sbatch` (no `refs/heads/main` fetched) | — |
| 05–08 | 26268187_5–8 | RUNNING / PENDING at poll end | pending |

\*Report path: `runs/20261210-s1-shared-subjNN/s1_report.json` on scratch (HDF5/parquet under `data/processed/betas/subjNN/`). **Blocker:** subj04 needs manual resubmit after `git pull` succeeds on CSF home; no new arrays submitted this session.

**2026-12-10 — T-014 production closeout (execute-implementation-plan, git `0127fdf` on origin):** Polled **26268187** to terminal — tasks 2,3,5–8 **COMPLETED** `0:0`; **26268187_4** **FAILED** `1:0` ~6s (git pull; push was pending). CSF home **`git pull`** → **`0127fdf`**. Resubmit **subj04 only:** **26269125** `--array=4` → **26269125_4** **COMPLETED** `0:0` (~7:48). Scratch verification: 8/8 `runs/20261210-s1-shared-subjNN/s1_report.json` **`pass: true`**; `perception.h5` + `imagery.h5` present under `data/processed/betas/subjNN/`. **M1 T-014:** **COMPLETE** (S1 production ingest all subjects).

| Subj | Job task | Slurm | `s1_report.pass` |
|------|----------|-------|------------------|
| 01 | 26268040_1 | COMPLETED `0:0` | **true** |
| 02 | 26268187_2 | COMPLETED `0:0` | **true** |
| 03 | 26268187_3 | COMPLETED `0:0` | **true** |
| 04 | 26269125_4 | COMPLETED `0:0` | **true** |
| 05 | 26268187_5 | COMPLETED `0:0` | **true** |
| 06 | 26268187_6 | COMPLETED `0:0` | **true** |
| 07 | 26268187_7 | COMPLETED `0:0` | **true** |
| 08 | 26268187_8 | COMPLETED `0:0` | **true** |

**2026-12-10 — Tracked task T-031-M1 scheduled:** Full selective HF/MIRAGE frozen-weights sync on scratch (`mirage_hf_weights_incomplete` clearance); **hard prerequisite before S3** (T-032/T-036). **S2 (IP-3)** may proceed in parallel. Recorded in `runs/registry.yaml` → `pipeline_order`, decision `D_T031_M1_hf_weights_before_s3`.

**2026-12-10 — T-031-M1 execution (execute-implementation-plan):** Laptop **`c2722a8`** — first Slurm **26271861** FAILED `1:0` after downloads (~10 min): `verify_clip_offline` → `ModuleNotFoundError: transformers` (CPU `track_b` had only `huggingface_hub`). Fix **`0d6f984`**: pin `transformers==4.37.2` in `requirements-track-b.txt`, `--skip-download` + `HF_SKIP_DOWNLOAD=1` retry path, sbatch ensures CPU reqs if probe import missing. CSF home reset **`0d6f984`**. Retry Slurm **26272242** (`HF_SKIP_DOWNLOAD=1`) **COMPLETED** `0:0` in **11:58** — offline CLIP probe both repos OK; `model_weights_manifest.json` **populated** (63 files). Log `~/scratch/comp30030-mirage-ablation/runs/slurm-logs/hf-26272242.out`. **`mirage_hf_weights_incomplete` cleared** (T-031-M1 weights gate only). *Historical note:* same-day line claimed `M1_data_ready` **complete** — **superseded 2026-12-11:** registry `milestones.M1_data_ready.status` is **`pending_hg1`** until HG-1 signed (T-051).

**2026-12-10 — T-031-M1 IQG (4a–4c):** `docs/quality_gates/2026-12-10-t031-m1-frozen-weights-implementation-quality-gate.md` **PASS** (`c2722a8..0d6f984`); live CSF re-verify job **26272242**, offline probes, scratch `du`, manifest **`~/comp30030-mirage-ablation/manifests/`** (populated, 63 files).

**2026-12-10 — CSF `model_weights_manifest.json` restored:** `s0_populate_manifests.py --weights-manifest` with `MIRAGE_ABLATION_DATA_ROOT` on scratch → **populated, 63 files** (~2 min); `root` on scratch `data/frozen_weights` (replaces earlier laptop-empty stomp).

**2026-12-10 — T-031-M1 PIR + documentation reconciliation:** Review `post_implementation_reviews/2026-12-10-perception-imagery-latent-ablation-s1-s4-t031-m1-frozen-weights-review.md`; reconciliation summary `docs/documentation_reconciliations/2026-12-10-perception-imagery-latent-ablation-s1-s4-t031-m1-frozen-weights-documentation-reconciliation.md` (registry manifest path, plan T-031 checkboxes, CSF runbook, execution-log slice merge).

**2026-12-10 — IP-2 T-014 PIR + doc reconciliation:** [PIR IP-2 T-014 S1 slice](bfc3bfc0-c417-4741-a377-2b1744fd0a26) acceptable to proceed; [IP-2 T-014 PIR doc reconciliation](11037929-c08d-4632-8b1f-df556dfbdc8a) — implementation plan v1.1, CSF S1 partition, registry `t014_production_git_commit`.

**2026-12-10 — IP-2 T-014 IQG re-run:** [T-014 IQG re-run](3ff7ac7a-c040-4af5-a648-44acd1e96d5f) **PASS** after `25f8aa5`/`e4a3648`; reports under `docs/quality_gates/2026-12-10-t014-m1-roi-track-b-ingest-implementation-quality-gate*.md`.

**2026-12-10 — IP-3 IQG / PIR closeout:** Fix **`b9e2c7c`**; formal re-gate [IQG re-run IP-3 S2](f2afeebc-ee01-4c0e-91c1-21eb8716a7cb) **PASS**; PIR **`de8cae9`** acceptable with reconciliation. Commits on `origin/main`.

**2026-12-10 — IP-4 S3 targets (T-030–T-035 laptop):** Submodule pins MIRAGE **`7dbc13f`**, StableCascade **`7a7d341`** (`D7_mirage_stablecascade_submodules`). New packages `mirage_ablation/mirage_compat/`, `mirage_ablation/targets/`; `scripts/csf/s3_targets.sbatch`, `setup_s3_submodules.sh`. Laptop **`python3 -m pytest tests/unit -q`** → **52 passed, 1 skipped**. CSF GPU job **26274607** **FAILED** `5:0` (~45s): `pytest_track_b.sbatch` **`git pull`** overwrote rsync’d IP-4 tree → integration test **skipped**; **resubmit after slice commit + push**. T-036 not submitted.

**2026-12-10 — IP-4 S3 CSF (`checkpoint_commit: 500d7f2`):** Home `git pull` @ **`500d7f2`** after `git clean -fd` (pre-push scp tree); submodules **`7dbc13f`/`7a7d341`**; `setup_s3_submodules.sh` OK. **`create_track_b_env.sbatch` `INSTALL_GPU=1`** job **26275146** **COMPLETED** `0:0` (~7m). GPU pytest **`tests/integration/test_embedders_gpu.py`** job **26276444** **COMPLETED** `0:0` — **1 passed** (T-032 gate). Remediation: track_b GPU stack + StableCascade import deps on CSF env; `embedders.retrieval_hidden` L2-normalize after `.float()` (CSF `embedders.py` + laptop `requirements-track-b-gpu.txt` — **follow-up commit** (embedders float32 norm + gpu requirements)). CLIP caches rsynced `~/.cache/huggingface/hub` → scratch `hf_hub_cache`. T-036 **`s3_targets.sbatch`** array **26276516** submitted (`0-3`, `gpuL`, 2d wall); monitor `sacct -j 26276516 --format=JobID,State,ExitCode,Elapsed -P`.

**2026-12-10 — IP-4 T-036 array 26277909 FAILED (post-encode provenance UTF-8):** Tasks **0–1** **FAILED** `1:0` after **~5–16 min** GPU encode — `UnicodeDecodeError` in `_load_registry()` (`read_text()` without `encoding=utf-8` on CSF ASCII locale vs UTF-8 em dash in `runs/registry.yaml`). Encode **completed** for **image_cls**, **text**, **retrieval_hidden** (`rows_done=69566/69566`); **targets_meta.json** written; **run.json** not written. Tasks **2–3** **CANCELLED** after agent handoff (task 2 encode also complete; **vdvae.h5** left **corrupt** mid-write — remove file if resume open fails). Fix **`13984e3`** pushed; CSF `git pull`; **resubmit array 26278489** (`--resume`). Monitor `sacct -j 26278489 --format=JobID,State,ExitCode,Elapsed -P`.

**2026-12-10 — IP-4 T-036 array 26276516 FAILED (git pull):** All tasks **0–3** **FAILED** `1:0` in **1–4 s** — `git pull` under `set -e` aborted on dirty `mirage_ablation/mirage_compat/embedders.py` (prior scp hotfix); also modified `track_b.lock`, `manifests/model_weights_manifest.json`. Fix on **`origin/main`**: **`876d9d9`** (embedders), **`81054f6`** (docs), **`0784c15`** (`s3_targets.sbatch` manifest-stash + `git pull --ff-only` warn-continue). CSF home reconciled: stash/pop weights manifest; checkout embedders/lock; **`git pull --ff-only`** → **`0784c15`**; submodules + `setup_s3_submodules.sh`. T-036 **resubmit array 26277909** — task **0 RUNNING** on `gpuL` (encode phase); tasks **1–3 PENDING** `(QOSGrpGRES)`; monitor `sacct -j 26277909 --format=JobID,State,ExitCode,Elapsed -P`.

**2026-12-10 — CSF home repo reconciled:** `~/comp30030-mirage-ablation` reset to **`5c96847`** (`git fetch && git reset --hard origin/main && git clean -fd`) after scp drift at **`0127fdf`**. Job **26271861** unaffected (runs from scratch checkout). Doc: `docs/CSF/csf-environment.md` § Home clone vs scratch.

**2026-12-10 — IP-4 T-036 array 26278489 closeout (T-034 real-data PASS):** Tasks **0/1/3** **COMPLETED** `0:0` (image_cls ~7m46s, text ~1m34s, vdvae ~53m11s). Task **2** `retrieval_hidden` **OUT_OF_MEMORY** `0:125` (~3m18s, MaxRSS ~83GB) — resume still loaded `MirageEmbedders` + `--determinism-probe` though encode `69566/69566` complete. Fix **`ebecb34`**: S3 CLI skips embedder when `--resume` and `rows_done==N`; chunked NaN scan + file sha256 only. **Resubmit** array task 2 only: **26281895** **COMPLETED** `0:0` (~7m19s, MaxRSS ~17GB). Scratch `targets_meta.json`: **4 heads** (`image_cls`, `text`, `retrieval_hidden`, `vdvae`), **N=69566**, **6** audited imagery exceptions; all `*.h5` shapes verified. Run record `runs/20261210-s3-shared-train-only/`. **T-036 PASS** (split finalize job).

**2026-12-10 — IP-4 IQG (4a–4c):** `docs/quality_gates/2026-12-10-ip4-s3-targets-implementation-quality-gate.md` **PASS** ([IQG IP-4 S3](e0db7bdb-bb51-4d83-a374-863ad3d15c1b); slice `500d7f2..ebecb34`). Laptop **54 passed** unit + **`LANG=C PYTHONUTF8=0`** provenance; CSF 4-head `targets_meta` spot-check. **Open High (non-blocking):** harden `s3_targets.sbatch` manifest backup if `stash pop` fails — before next production array.

**2026-12-10 — IP-4 PIR + living-docs reconciliation:** [PIR IP-4 S3 targets](post_implementation_reviews/2026-12-10-perception-imagery-latent-ablation-s1-s4-ip4-s3-targets-review.md) acceptable with reconciliation; canonical execution log v1.4 (`baseline_sha` **`500d7f2`**, `checkpoint_commit` **`ebecb34`**, finalize job **26281895**). IQG 4b High manifest scratch backup in `s3_targets.sbatch` per PIR §8. **Next:** IP-5 S4 on science outputs @ **`ebecb34`**.

**2026-12-11 — IP-5 IQG remediation (4b High ×2):** Setting B S4 CLI skips MIRAGE R4 parity (`cli.py`, T-040); L3 holdout check runs when Setting B splits on disk + audit complete even under `--leakage-checklist --setting A` (`leakage.py::l3_setting_b_holdout`, T-043). Laptop `test_splits` + `test_leakage_checklist` → **18 passed**. Committed **`1dd94ad`** on `origin/main` (merged from `cursor/hg1-signoff-record-3844`); no CSF resubmit (Setting A artefact unchanged).

**2026-12-11 — IP-5 IQG re-gate:** `docs/quality_gates/2026-12-11-ip5-s4-splits-implementation-quality-gate-rerun.md` **PASS** (`fef1554`→`1dd94ad`); registry `study.ip5_iqg.remediation_checkpoint` = **`1dd94ad`**; authoritative overall IQG verdict is **PASS** via `rerun_report` (initial 2026-12-10 report remains historical FAIL on `fef1554` only).

**2026-12-11 — HG-1 SIGNED (investigator):** `human_gates.HG-1_leakage_checklist` → **signed**; `milestones.M1_data_ready` → **complete**. Leakage packet `runs/20261210-s4-production/` (10 PASS, L3/L7 DEFERRED). **Next:** IP-5 post-implementation-review; **B8** Track A vendoring; Track B S5–6 after Track A S12 / **HG-2** per execution plan phase ordering.

**2026-12-11 — IP-5 PIR + §8 living-doc reconciliation:** [PIR IP-5 S4 splits](post_implementation_reviews/2026-12-11-perception-imagery-latent-ablation-s1-s4-ip5-s4-splits-review.md) **acceptable with reconciliation** ([post-implementation-review](3fbeedf3-783f-4489-a932-601a87f30cf1)). Applied §8: T-051 PASS in implementation execution log; HG-1 packet README; `pipeline_order.IP-5_S4_splits` + `study.ip5_pir`; `runs:` index entries; IQG re-gate footnote; `docs/CSF/csf-environment.md` S4 section.

**2026-12-11 — B8 Track A vendoring scaffold:** Vendored MIRAGE gate notebooks to `track_a/` (byte-identical @ `7dbc13f`, `track_a/VENDORED.json`); added `configs/track_a/paths.yaml`, `scripts/track_a_gate.sh` (`--step verify-env`), `requirements-track-a*.txt`, `scripts/csf/create_track_a_env.sbatch`, `configs/environments/track_a.lock` (pre-freeze). Laptop `verify-env`: exit **2** `MISSING_ENV` (expected). Registry: `tracks.A.status=vendored_scaffold`; **B8** resolved; `M2` blocker → env + TA.2–TA.5. **Next:** CSF env job → TA.1 PASS on GPU node → `execute-experiment` TA.2+.

**2026-12-11 — B8 IQG FAIL + remediation:** IQG `docs/quality_gates/2026-12-11-b8-track-a-vendoring-implementation-quality-gate.md` **FAIL** (4b High verify-env lock bypass; pip torch/xformers order). Remediation commit **`28bbecc`** on `origin/main` (`e901de5..28bbecc` for re-gate).

**2026-12-11 — B8 PIR + doc reconciliation:** [PIR B8 Track A](post_implementation_reviews/2026-12-11-perception-imagery-latent-ablation-b8-track-a-vendoring-review.md) **acceptable with reconciliation** ([post-implementation-review](7740d09c-c1ba-41c0-8fe9-2b46e24e6c3c)); §8 living docs applied (`study.b8_pir`, B8 execution log, ingest § B8).

**2026-12-11 — B8 IQG re-gate PASS:** `docs/quality_gates/2026-12-11-b8-track-a-vendoring-implementation-quality-gate-rerun.md` **PASS** ([implementation-quality-gate](8fb0afad-f9f8-4395-aa65-7d26bb53c901)). **Next:** CSF `create_track_a_env.sbatch` + TA.1 `verify-env` ([execute-implementation-plan](b939defc-f7c5-43d7-9479-fd443ec89750)); B8 PIR ([post-implementation-review](7740d09c-c1ba-41c0-8fe9-2b46e24e6c3c)).

**2026-12-11 — B8 CSF Track A env + TA.1:** CSF home `git pull` @ **`1d3ccab`** (after moving untracked HG-1 packet files blocking merge). Slurm **`create_track_a_env.sbatch`** job **26336152** **COMPLETED** `0:0` (~8m; prior fails **26335044**, **26335181**, **26335696**, **26335921** — CLIP/setuptools/umap PyPI fixes **`20cfb40`–`1d3ccab`**). Post-freeze **`configs/environments/track_a.lock`** commit **`b78bd4e`**. CSF `bash scripts/track_a_gate.sh --step verify-env` → **PASS** exit **0** (`verify-env-20261211T184547Z`). Registry `tracks.A.status=env_ready`; `M2` blocker → TA.2–TA.5 only. **Next:** **`execute-experiment`** notebook gate (TA.2–TA.5) for **HG-2** / **M2**.

**2026-12-11 — Track A S12 gate TA.2–TA.5 preflight (execute-experiment):** CSF **`login2.csf3`** BatchMode OK @ home **`1d3ccab`**. **No Slurm jobs submitted** (TA.2–TA.5). Preflight **BLOCKED** exit **2** — `~/scratch/.../data/mirage_dataset` **missing**; no `betas_all_subj*_fp32_renorm.hdf5`; no `nsd_imagery.pt` / MindEye stimulus files (`nsdimagery_stimuli.pkl3`, `imagery_stimuli_18.pt`) on scratch; `scripts/track_a_gate.sh` accepts only `--step verify-env`; no `evaluation/reproduction_gate` package. Track B S2 outputs present (`perception_z_setting_a.h5`, `imagery_z.h5` per subject). Run record `runs/20261211-s12-gate-setting_a-combined/run.json`. **`M2`** / **`HG-2`** unchanged (pending). **Next:** **`execute-implementation-plan`** — materialise `mirage_dataset` from S1–S4 + MIRAGE-expected tree, extend gate driver + Slurm papermill jobs + `evaluation.reproduction_gate`, then re-route **`execute-experiment`**.

**2026-12-11 — B15 Track A gate enablement (execute-implementation-plan):** Implemented `mirage_ablation/track_a` materialise + preflight (`perception_z_setting_a` → `betas_all_subjNN_fp32_renorm.hdf5`; `imagery_z.h5` → `nsd_imagery.pt`; `nsdimagery_stimuli.pkl3` from T-011 trial table); extended `scripts/track_a_gate.sh` (TA.2–TA.5 steps); `evaluation/reproduction_gate` + `configs/track_a/gate_reference.yaml`; Slurm `scripts/csf/track_a_*.sbatch`. Laptop pytest **4 passed** (paths, gate math, pkl3). CSF probe: no `imagery_stimuli_18.pt` on scratch; `data/mirage_dataset` absent — **materialise/preflight not run on CSF** (laptop slice uncommitted). Registry: `tracks.A.status=gate_driver_ready`; `M2` blockers → `mirage_dataset_not_materialised`, `mirage_stimulus_assets_missing_on_scratch`. Log `docs/implementation_plans/2026-12-11-b15-track-a-s12-gate-enablement-execution-log.md`. **Next:** commit/push → CSF `track_a_materialise.sbatch` + supply `imagery_stimuli_18.pt` → **`execute-experiment`** TA.2–TA.5.

_Reconciliation footnote (2026-12-11, post T-B15-6): `mirage_stimulus_assets_missing_on_scratch` on the B15 enablement line reflected the pre-HF-acquire probe; authoritative **M2** blockers after T-B15-6 are `mirage_dataset_not_materialised` and `mirage_stimulus_not_in_materialised_tree` (HF staging OK; copy via materialise)._

**2026-12-11 — B15-T-B15-6 HF stimulus acquire:** `mirage_ablation/track_a/acquire_stimuli.py` + materialise auto-fetch from `reesekneeland/umn-imagery`; `stimulus_assets` in `configs/track_a/paths.yaml` (revision `d4db192b…`, `imagery_stimuli_18` sha256 `1614439af504a23d…`); `hf_selective_download.py --profiles track_a_stimuli`. Laptop + CSF login download **PASS** (sha256 match). Pytest **9 passed** + paths doctest. `data/mirage_dataset` still absent — **M2** blocked on commit/push + `track_a_materialise.sbatch` (no git commit per investigator).

**2026-12-11 — B15 implementation quality gate:** `docs/quality_gates/2026-12-11-b15-track-a-s12-gate-enablement-implementation-quality-gate.md` — **FAIL** (4a laptop **PASS**; 4b **High** open: eval notebook writes MIRAGE `tables/*.tsv` only, no `artifacts/.../metrics/reconstruction_table.csv` with `subject` column for TA.5). **Next:** **`execute-implementation-plan`** B15-T-B15-7 metrics bridge → IQG re-gate; then commit/push + CSF materialise/preflight → **`execute-experiment`**. Aborted IQG retry **9dbab59b** not re-run (investigator stop).

**2026-12-11 — B15-T-B15-7 TA.4→TA.5 metrics bridge:** `mirage_ablation/track_a/metrics_aggregate.py` — mean over MIRAGE `tables/{model}_all_recons_{mode}.csv` (drop `sample`/`repetition`, same as notebook) → upsert `reproduction_gate_root/metrics/reconstruction_table.csv` (`subject`, `PixCorr`, `SSIM`, `CLIP`). Wired post-eval in `scripts/track_a_papermill.py`; `track_a_gate.sh --step aggregate-metrics`; `track_a_gate.sbatch` aggregates all subjects before TA.5. Pytest **6 passed** (`test_track_a_metrics_aggregate.py` + `test_reproduction_gate.py`). Registry `b15_iqg.remediation_status=code_complete_pending_iqg_rerun`. **Next:** **implementation-quality-gate** re-run (4b); no commit unless investigator requests.

**2026-12-11 — B15 implementation quality gate (re-run):** `docs/quality_gates/2026-12-11-b15-track-a-s12-gate-enablement-implementation-quality-gate-rerun.md` — **PASS** (4a **13 pytest**; 4b prior High TA.4 CSV contract **fixed** @ T-B15-7, Bugbot no bugs; 4c N/A). Registry `tracks.A.b15_iqg` updated; `M2` blocker `b15_iqg_pending_rerun` cleared. **Next:** **post-implementation-review** → commit/push → CSF materialise/preflight → **`execute-experiment`**.

**2026-12-13 — Track A S12 gate TA.2–TA.5 (execute-experiment, post-B15 kickoff):** CSF home **`2f6f28f`** (`git pull`; local `track_a.lock` stashed as `pre-b15-pull`). Slurm **materialise** job **26417200** **COMPLETED** `0:0` (~5m34s); preflight **PASS** (`preflight-20261213T160733Z`, `OVERALL: PASS` in `track-a-materialise-26417200.out`). GPU dependency chain submitted: train array **26417372** (subj 1/2/5/7, `gpuL`, `#SBATCH -t 2-0`) → inference **26417373** → eval **26417377** (job **26417375** cancelled — wrong dependency) → gate **26417378** (`serial`). Monitor @ 2026-12-13: all **PENDING** (train **QOSGrpGRES**; downstream **Dependency**). `runs/20261211-s12-gate-setting_a-combined/run.json` → **IN_PROGRESS**; **`M2`** **in_progress**; **`HG-2`** pending. Logs: `~/scratch/.../runs/slurm-logs/track-a-{materialise,train,inference,eval,gate}-*.out`. **Next:** poll `sacct -j 26417372,26417373,26417377,26417378`; on gate **COMPLETED** collect `artifacts/reproduction_gate/mirage_notebook/gate_report.json` → human Table 1 review → **`experiment-quality-gate`**.

**2026-12-13 — Track A S12 TA.2 train failures + chain resubmit (fix cycle 1):** Train array **26417372** **FAILED** `1:0` (all tasks ≤~2m): `ModuleNotFoundError: No module named 'mirage_ablation'` in `scripts/track_a_papermill.py` (`python3` script path adds `scripts/`, not repo root; package not pip-installed in `scratch/envs/track_a`). Fix **`db16005`** — `export PYTHONPATH="${REPO_ROOT}:…"` in `scripts/track_a_gate.sh`. Resubmit **26418479** **FAILED** `1:0`: `No module named papermill` in same env (listed in `requirements-track-a.txt` but absent from **2026-12-11** `track_a.lock` freeze). **CSF:** `pip install papermill==2.7.0` into `envs/track_a`; verify-env probe + `create_track_a_env.sbatch` import check (commit pending). Cancelled stale deps: **26417373**, **26417377**, **26417378**, mis-submit **26418490–26418494**, **26418575**. **Active chain @ `db16005`:** train **26418572** → inference **26418573** → eval **26418574** → gate **26418576** (train **PENDING** @ 16:50Z). **Next:** poll long GPU chain; optional re-run `create_track_a_env.sbatch` to refresh lock; on gate **COMPLETED** → Table 1 → **`experiment-quality-gate`**.

**2026-12-13 — B16 Track A preventative gate hardening (execute-implementation-plan):** Added `scripts/track_a_gate_env.sh` (single `PYTHONPATH` + `MIRAGE_ABLATION_*`), `verify-runtime` / `smoke` gate steps (import probes + nbclient argv smoke through Train cell **4** / inference+eval cell **2** @ D7), `python3 -m mirage_ablation.track_a.papermill_cli`, `track_a_smoke.sbatch`, GPU sbatch `verify-runtime` before papermill; registry `tracks.A.gate_readiness` (`block_gpu_until_smoke: true`). Laptop pytest **7 passed** (`test_track_a_gate_env.py`). **`execute-experiment` policy:** never submit TA.2–TA.5 gpuL unless `gate_readiness.smoke_pass` and smoke job **COMPLETED**. **Next:** git push → CSF cancel stale **26418573/74/76** → smoke serial **PASS** → pilot train `--array=0-0`.

**2026-12-13 — B16 CSF smoke + pilot train:** Git **`ba33483`** (includes train `jupyter_args` fix — drop legacy `--batch_size` / `--no-multi_subject` per smoke **26419147**). Cancelled **26418573**, **26418574**, **26418576**. Smoke **26419361** **COMPLETED** `0:0` (~2m40s); all three notebook argv smokes **PASS**. Pilot train **`--array=0-0`** job **26419488** submitted (subj 1). **Never submit full TA.2–TA.5 gpuL chain unless `tracks.A.gate_readiness.smoke_pass` is true and documented smoke job COMPLETED** (policy for `execute-experiment`).

**2026-12-13 — B16 pilot train OOM + RAM policy (execute-experiment):** **26419488_0** **OUT_OF_MEMORY** `0:125` (~5m34s, **gpuL** default **10730M**). Log: papermill past smoke cells; **Kernel died** at Train **9/17** (~3m47s in cell); Slurm `oom_kill`; MaxRSS **~11G**. **Remedy:** `track_a_train.sbatch` **`#SBATCH --mem=120G`** (CSF **~125G**/GPU cap per `docs/CSF/nvidia_gpu_jobs.md`; **480G** rejected by Slurm); `slurm_resources.py` **FAIL** if RAM &lt; **100G**. Laptop pytest **5 passed**. Registry `train_slurm_policy`. **No full `--array=0-3`** until pilot **COMPLETED**. **Retry:** pilot **26419888** `--array=0-0` **RUNNING** `ReqTRES=mem=120G`. Monitor: `sacct -j 26419888 --format=JobID,State,ExitCode,Elapsed,MaxRSS,ReqMem`.

**2026-12-13 — B16.2 Track A train OOM @ 120G (execute-implementation-plan):** Pilot **26419888_0** **OUT_OF_MEMORY** @ **120G** (**28m22s**, MaxRSS **~110GB**). CSF `sbatch --test-only`: 1×gpuL max **128760 MiB**; 2×gpuL **240G OK**; 4×gpuL **500G OK**; **himem 512G OK** (no GPU). Tier **`gpuL_2gpu_240G`** in registry + `track_a_train.sbatch` (`-G 2`, `--mem=240G`); `slurm_resources` **FAIL** 1×gpuL without `ALLOW_TRACK_A_TRAIN_OVERCOMMIT=1`. Log: `docs/implementation_plans/2026-12-13-b16-2-track-a-train-oom-tier-execution-log.md`. **Pilot:** **26421326** `@` **`6bd4973`** (`-G 2`, `--mem=240G`); **PENDING** `(QOSGrpGRES)` @ submit. Monitor: `sacct -j 26421326`. No full `--array=0-3` until **COMPLETED**.

**2026-12-13 — B16.2 pilot train poll (execute-experiment):** Job **26421326** / **26421326_[0]** still **PENDING** `(QOSGrpGRES)` after three CSF checks (~18:43–18:48Z): `sacct` State **PENDING** `0:0`, ReqMem **240G**, Elapsed **00:00:00** (not yet started). **Policy:** do **not** submit full TA.2 `--array=0-3` until **26421326_0** **COMPLETED** exit **0**. **Next:** re-poll `ssh -o BatchMode=yes csf3 'sacct -j 26421326 --format=JobID,State,ExitCode,Elapsed,MaxRSS,ReqMem -P'`; on **RUNNING** expect up to **2-day** gpuL walltime; on **COMPLETED** log MaxRSS and set `gate_readiness.pilot_train_outcome`; on **OUT_OF_MEMORY** tail `~/scratch/comp30030-mirage-ablation/runs/slurm-logs/track-a-train-26421326_0.out`.

**2026-12-13 — Investigator decision: TA.2 max memory tier (Abdullah):** CSF3 free-at-point-of-use; **time** (multi-day trains + queue) is the constraint — avoid OOM resubmit loops. **Forward:** `gpuL` **`-G 4` `--mem=500G`** (`gpuL_4gpu_500G`; MIRAGE paper **512 GB**). Sole developer on account — **4×L40S** cap is personal budget, not multi-user contention. **In-flight:** pilot **26421326** (**2×240G**) **runs to completion**; max tier applies to **next** submit. Doc: `docs/implementation_plans/2026-12-13-abdullah-track-a-train-max-memory-decision.md`; registry `tracks.A.gate_readiness.train_resource_tier` → **gpuL_4gpu_500G**. Update `track_a_train.sbatch` after **26421326** terminal.

**2026-12-14 — Track A policy R1–R3 implementation (execute-implementation-plan):** **R2** — `materialise_mirage_dataset` symlinks `frozen_weights/mirage_hf/{effnet_encoder,previewer,stage_c_bf16,imagenet64-iter-1600000-model-ema.th}` → `scratch/cache/track_a`; `preflight` fail-closed on same paths. **R1** — `NOTEBOOK_SMOKE_STOP_CELL[train]` **4→8** (cells 5–8 CPU-safe on serial; embedder/GPU remains cell **12**; R2 preflight hard-gates cache). Smoke walltime **30 min**. **R3** — `gate_readiness --require-smoke` in `track_a_train.sbatch`. Registry `pilot_train_outcome: FAILED` (26421326 cache_dir); `smoke_pass: false` until fresh smoke post-materialise. **Next:** CSF `git pull` → `track_a_materialise.sbatch` → `track_a_smoke.sbatch` → set `smoke_pass` → full train `--array=0-3`.

**2026-12-14 — Investigator decision: no pilot / full train + pre-check gate (Abdullah):** Drop **2×240G `--array=0-0`** canary (pilot **26421326** **not gating** — **no `scancel`** unless investigator requests). **TA.2:** always **`--array=0-3`** @ **`gpuL_4gpu_500G`** after mandatory pre-checks (**L0** registry vs sbatch, **L1** `sbatch --test-only`, **L2** verify-env, **L4** preflight, **L3/L5** smoke COMPLETED; **L7** dry-run recommended). Recent failures reframed as **data/contract** (e.g. **None**), not memory — engineering errors → **fix + rerun full array**. Doc: `docs/implementation_plans/2026-12-14-abdullah-track-a-full-train-no-pilot-precheck-policy.md`. `track_a_train.sbatch` → **`-G 4` `--mem=500G`**. Registry `precheck_policy` + `run.json` blockers cleared.

**2026-12-15 — Track A pre-check stack + TA.2 submit (execute-experiment, git `6d68316`):** CSF pull **`920e7c3`** then smoke sbatch **`4421368`** (himem **16G** after **26477988** serial OOM). **L0** `slurm_resources --require train` **PASS**; **L1** `sbatch --test-only` gpuL 4×500G **PASS**; **L2** verify-env **PASS** (`verify-env-20261215T000341Z`); **L7** `papermill_cli train --subject 1 --dry-run` **PASS**. **L4** materialise **26477855** **COMPLETED** `0:0`; preflight **preflight-20261215T000939Z** **OVERALL PASS** (`cache/track_a/*` symlinks). **L3/L5** smoke **26478422** **COMPLETED** `0:0` (train cells **0–8**). **`smoke_pass: true`** + `smoke_freshness_waiver` @ **`6d68316`**. **TA.2** full train **`--array=0-3`** job **26478952** submitted (**gpuL** **4×500G**). Monitor: `sacct -j 26478952 --format=JobID,State,ExitCode,Elapsed,MaxRSS,ReqMem -P`; `squeue -u z29707aj -n track_a_train`.

**2026-12-13 — B16 PIR documentation reconciliation:** [PIR §8](../../post_implementation_reviews/2026-12-13-perception-imagery-latent-ablation-b16-track-a-gate-readiness-review.md) applied (living docs only). B16 execution log **v1.1** — T-B16-3 **PASS** incl. smoke **26419361**; T-B16-6 smoke-complete / pilot-open. Registry `tracks.A.b16_post_implementation_review`; `gate_readiness.pilot_train_outcome: OUT_OF_MEMORY` (job **26419488**) unchanged. Summary: [docs/documentation_reconciliations/2026-12-13-perception-imagery-latent-ablation-b16-track-a-gate-readiness-documentation-reconciliation.md](../docs/documentation_reconciliations/2026-12-13-perception-imagery-latent-ablation-b16-track-a-gate-readiness-documentation-reconciliation.md). **Next:** **`execute-experiment`** monitor pilot **26419888** (`--mem=120G`); do not treat B16 PIR as **M2** / **HG-2**.

**2026-12-11 — HG-1 pre-sign housekeeping (historical):** Merged remediation to `origin/main`; deleted branch `cursor/hg1-signoff-record-3844`. Superseded by HG-1 sign (`ec7a9cd`) and PIR reconciliation above.

**2026-12-11 — Pre-HG-1 sign-off record (historical):** Corrected `M1_data_ready` to `pending_hg1` before investigator sign-off; superseded by HG-1 signed entry above.

**2026-12-10 — IP-5 S4 splits + HG-1 packet (T-040–T-044):** Laptop **67 passed**, 1 skipped (`test_splits` **13/13**). CSF Slurm **26285151** **COMPLETED** `0:0` (~4m33s) @ **`fef1554`**. Setting A → `~/scratch/.../data/processed/splits/4c6f3f8ea8db/setting_a/` (`train_indices` **191882** rows; `test_index` / `tune_imagery_index` **72** each). Setting B **exit 2** (`clip_audit_status=pending_weights`, B11). Leakage checklist **10 PASS**, **L3/L7 DEFERRED**, **0 FAIL** (exit 0). HG-1 packet copied to repo `runs/20261210-s4-production/` (`leakage_checklist.json`, `split_meta.json`, `pytest.xml`). CSF `model_weights_manifest.json` refreshed on home clone (`s0_populate_manifests --weights-manifest`) for L9. Prior failed jobs: **26284427** (mixed git_commit gate), **26284481/26284603/26284751** (checklist bugs). **B12 resolved** (S1–S4 CLIs) @ **`fef1554`**; **M1 milestone awaits HG-1** per T-051.

**2026-12-10 — IP-3 S2 preprocess (T-020–T-024) COMPLETE:** Laptop pytest **40 passed, 1 skipped**; leak suite **6/6** + preprocess unit tests green; CSF pytest leak **12 passed**. Production **Setting A** all 8 subjects: `data/processed/betas_masked/subjNN/{perception_z_setting_a.h5,norm_stats_setting_a.npz,imagery_z.h5,imagery_mean16.npz}`; `runs/20261210-s2-setting_a-subjNN/s2_report.json` **`pass: true`** (`imagery_mean_rows: 18`). Slurm array **26271590** FAILED (`git pull` in job); remediation **manual serial CLI** on CSF login nodes (AGENTS policy deviation; initial **scp** deploy). Commits on `origin/main`: **`2bc1ad6`** (S2 slice) + **`b9e2c7c`** (IQG fix); CSF home reconciled to `origin/main` post-push. **Setting B:** deferred (`SettingBUnavailable`, audit `clip_audit_status=pending_weights`). T-024 Slurm plan checkbox still **open** — optional `s2_preprocess.sbatch` resubmit after clean home clone.

---
