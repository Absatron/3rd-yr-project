# CSF3 environment bootstrap (z29707aj)

Reference for **manual setup** and **execute-experiment** agents. Verified on login nodes **2026-10-05** (see terminal log in project history).

Related: [ssh-access.md](./ssh-access.md) · [AGENTS.md](../../AGENTS.md) · scratch policy in [response.md](./response.md).

## Every interactive / agent SSH session on CSF

As of **2026-10-26**, CSF removed general access to the shared `miniforge` module (see `/opt/apps/etc/modulefiles/interpreters/miniforge/README`). Use a **user install** at `~/miniforge3` (one-time):

```bash
curl -fsSL -o /tmp/Miniforge3-Linux-x86_64.sh \
  https://github.com/conda-forge/miniforge/releases/latest/download/Miniforge3-Linux-x86_64.sh
bash /tmp/Miniforge3-Linux-x86_64.sh -b -p "${HOME}/miniforge3"
source "${HOME}/miniforge3/etc/profile.d/conda.sh"
```

Slurm jobs and agents source `scripts/csf/csf_conda_bootstrap.sh` (tries `~/miniforge3`, then legacy `module load miniforge`).

```bash
source ~/comp30030-mirage-ablation/scripts/csf/csf_conda_bootstrap.sh
export PATH="$HOME/.local/bin:$PATH"
cd ~/comp30030-mirage-ablation
```

Track B jobs use conda env `~/scratch/comp30030-mirage-ablation/envs/track_b` (Python **3.11**, not the base miniforge Python).

Optional — append to `~/.bashrc` on CSF (once):

```bash
source ~/comp30030-mirage-ablation/scripts/csf/csf_conda_bootstrap.sh
export PATH="$HOME/.local/bin:$PATH"
```

**Legacy (pre-2026-10-26):** `module load miniforge` → Python 3.12.8 — no longer available on login or serial nodes.

## Mac SSH (common mistake)

| Wrong | Right |
|-------|--------|
| `ssh -Y ~/.ssh/id_ed25519_csf3 user@host` | `ssh -Y csf3` (key in `~/.ssh/config`) |
| | or `ssh -Y -i ~/.ssh/id_ed25519_csf3 z29707aj@csf3...` |

`-Y` is X11 only; `-i` is the identity file.

## Hugging Face Hub

- **Do not** use `curl hf.co/cli/install.sh` before conda is available (needs Python 3.10+). Use `csf_conda_bootstrap.sh` or `~/miniforge3`.
- **Pin** `huggingface_hub` **&lt; 1.0**. Version **2.x** breaks downloads (`TypeError: process() takes no keyword arguments` with `httpx2`).

```bash
source ~/comp30030-mirage-ablation/scripts/csf/csf_conda_bootstrap.sh
export PATH="$HOME/.local/bin:$PATH"
python -m pip install --user "huggingface_hub>=0.26,<1.0"
hf auth whoami    # expect: Absatron (token stored under ~/.cache/huggingface/ on CSF home)
```

Smoke test:

```bash
hf download reesekneeland/MIRAGE .gitattributes \
  --repo-type dataset --local-dir /tmp/hf-smoke
```

**Weights destination (project):**

```bash
SCRATCH=~/scratch/comp30030-mirage-ablation
mkdir -p "$SCRATCH/data/frozen_weights/mirage_hf"
# Use snapshot_download / hf download with allow_patterns per prerequisites doc
```

HF auth lives on **CSF home**, not the laptop. Do **not** commit tokens; `.env` in the git repo is for local-only secrets if needed.

## AWS CLI (NSD S3)

No personal AWS account required for the public bucket:

```bash
# One-time install (user-local):
curl -fsSL https://awscli.amazonaws.com/v2/install.sh | bash
export PATH="$HOME/.local/bin:$PATH"

aws s3 ls s3://natural-scenes-dataset/ --no-sign-request
```

**Sync target:**

```bash
SCRATCH=~/scratch/comp30030-mirage-ablation
# Dry-run first; see docs/execution/data-and-compute-prerequisites.md
aws s3 sync --dryrun --no-sign-request \
  s3://natural-scenes-dataset/nsddata/experiments/nsdimagery/ \
  "$SCRATCH/data/raw/nsd_imagery/metadata/"
```

Run large syncs via **Slurm** when possible (login node = staging only, no heavy compute).

## Scratch storage (`~/scratch`)

| Topic | Detail |
|-------|--------|
| Path | `~/scratch/comp30030-mirage-ablation` → `/net/scratch/z29707aj/comp30030-mirage-ablation` |
| Quota | **No per-user TB quota** on scratch (fair use on shared Lustre ~1.9 PB pool) |
| Cleanup | Files **not read/written for 3 months** may be auto-deleted; **not backed up** |
| Archive | Copy important results to **home** or **RDS** per `docs/CSF/response.md` |

Check space:

```bash
df -h ~/scratch
du -sh ~/scratch/comp30030-mirage-ablation
```

## Home clone vs scratch (before `sbatch`)

**`~/comp30030-mirage-ablation` on CSF home** must match **`origin/main`** before jobscripts that run `git pull --ff-only`. Ad-hoc **scp** of Python/sbatch files (e.g. while laptop commits are pending) leaves modified/untracked files and breaks pull — same failure mode as S2 array **26271590** and HF job **26271861** log preamble.

After laptop **`git push`**, on CSF home (code only; scratch data untouched):

```bash
cd ~/comp30030-mirage-ablation && git fetch origin && git reset --hard origin/main && git clean -fd
```

Prefer **`git pull --ff-only`** only when `git status` is clean.

## Agent command template (from Mac)

Prerequisite: `ssh -O check csf3` → `Master running`.

```bash
ssh csf3 'source ~/comp30030-mirage-ablation/scripts/csf/csf_conda_bootstrap.sh; export PATH=$HOME/.local/bin:$PATH; cd ~/comp30030-mirage-ablation && git pull && aws s3 ls s3://natural-scenes-dataset/ --no-sign-request | head -3'
```

## Slurm

Smoke-tested 2026-10-21: `scripts/csf/slurm_smoke.sbatch` job `23495544` (serial, exit `0:0`). `csf.slurm_tutorial_complete: true` in `runs/registry.yaml`.

### M1 perception beta sync (`sync_m1_perception_subj.sbatch`)

| Topic | Detail |
|-------|--------|
| **Production beta (D1)** | `betas_fithrf_GLMdenoise_RR/` — set via `BETA_VERSION` (default in script). Legacy **v2** `betas_fithrf/` remains on scratch until investigator approves deletion |
| **On scratch (2026-12-09)** | v3 perception + imagery **8/8** (arrays `26187311`, `26187312`, T-004b PASS); legacy v2 `betas_fithrf` / `nsdimagerybetas_fithrf` trees retained until deletion approved — see `runs/registry.yaml` |
| **Workload** | `aws s3 sync --delete` of one subject’s perception betas (~45–65 GB) — **I/O-bound** |
| **Partition** | **`serial`** (`#SBATCH -p serial`, 1 CPU). Do **not** use GPU partitions; avoid **`multicore`** unless queue diagnosis shows fast starts |
| **Submit (one subject)** | `sbatch -D ~/scratch/comp30030-mirage-ablation --export=SUBJ=02,BETA_VERSION=betas_fithrf_GLMdenoise_RR ~/comp30030-mirage-ablation/scripts/csf/sync_m1_perception_subj.sbatch` |
| **Submit (8 parallel, T-004b)** | `sbatch -D ~/scratch/comp30030-mirage-ablation ~/comp30030-mirage-ablation/scripts/csf/sync_m1_perception_array.sbatch` (`#SBATCH -a 1-8%8` → subj01…08) — investigator-approved deviation from sequential policy (2026-12-09) |
| **Imagery v3 (T-004b)** | `sync_m1_imagery_array.sbatch` or per-subject `sync_m1_imagery_subj.sbatch` + `sync_m1_imagery_betas.sh` |
| **ROI masks (before T-014)** | **Not** part of T-004b perception sync (`nsddata_betas/...` only). Required: `nsddata/ppdata/subjNN/func1pt8mm/roi/nsdgeneral.nii.gz` on scratch for all 8 subjects. **`sync_m1_roi_array.sbatch`** (`#SBATCH -a 1-8%8`, `serial`) or `sync_m1_roi_subj.sbatch` + `sync_m1_roi.sh`. Submit: `sbatch -D ~/scratch/comp30030-mirage-ablation ~/comp30030-mirage-ablation/scripts/csf/sync_m1_roi_array.sbatch` |
| **Why not multicore** | On CSF3 (2026-10-26), `multicore` jobs sat **PENDING (Priority)** for days; **`serial`** started within ~1 minute |
| **Runtime** | ~7–45 min active sync per subject once **RUNNING** (depends on subject size and retries) |
| **Monitor** | `squeue -u $USER`; `sacct -j JOBID -X`; `tail slurm-m1-subj-JOBID.out`; `du -sh ~/scratch/.../data/raw/nsd/betas/subjNN` |
| **Transient failures** | `AWS_IO_SOCKET_TIMEOUT` near end of sync → job **FAILED** with partial scratch; **re-sbatch same SUBJ** (sync resumes). Script retries up to 3 passes with adaptive AWS retries. |
| **Queue diagnosis** | `scontrol show job JOBID` → `Reason=` and `StartTime=` (estimated). `Reason=Priority` on `multicore` ≠ script failure |

### S1 production ingest (`s1_ingest.sbatch`, T-014)

| Topic | Detail |
|-------|--------|
| **Prerequisite** | **D1** v3 betas on scratch (T-004b); **`sync_m1_roi_*`** for all 8 subjects (`nsdgeneral.nii.gz` — **not** in perception beta sync). ROI preflight in `s1_run.py` fails fast with sync pointers if missing |
| **Script** | `~/comp30030-mirage-ablation/scripts/csf/s1_ingest.sbatch` (`#SBATCH -a 1-8%4`, 1-day walltime). File header may still show `#SBATCH -p serial`; **production submit overrides partition** |
| **Partition (T-014 executed)** | **`multicore_small -n 4 --mem=16G`** — serial OOM on full-session pilot (**26206673**). Contrasts with **M1 sync** jobs above, which stay on **`serial`** (I/O-bound, lower RAM). Do not submit full-session S1 on serial without scoped `--sessions` |
| **Submit** | `sbatch -p multicore_small -n 4 --mem=16G -D ~/scratch/comp30030-mirage-ablation --export=ALL,BETA_VERSION=betas_fithrf_GLMdenoise_RR --array=1-8%4 ~/comp30030-mirage-ablation/scripts/csf/s1_ingest.sbatch` (pilot: `--array=1`) |
| **CLI** | Production jobscript passes **`--overwrite`** for investigator-approved reruns after pilot/remediation |
| **Outputs** | `$SCRATCH/data/processed/betas/subjNN/{perception.h5,imagery.h5,...}`; run records `$SCRATCH/runs/YYYYMMDD-s1-shared-subjNN/s1_report.json` |
| **Remediation** | Expect partial arrays + resubmits (ROI gaps, `git pull` lag) — see `runs/registry.yaml` → `s1_ingest_production_array`, `s1_ingest_production_array_2_8`, `subj04_resubmit` |
| **Authority** | Production ingest git SHA **`0127fdf`** (`runs/registry.yaml` → `provenance.t014_production_git_commit`) |

### S2 production preprocess (`s2_preprocess.sbatch`, T-024)

| Topic | Detail |
|-------|--------|
| **Prerequisite** | S1 complete for subject (`data/processed/betas/subjNN/` + trial tables); ROI on scratch; **D1** beta `betas_fithrf_GLMdenoise_RR` |
| **Script** | `~/comp30030-mirage-ablation/scripts/csf/s2_preprocess.sbatch` (`#SBATCH -p serial`, `-a 1-8%4`, 1-day walltime) |
| **Env vars** | `BETA_VERSION` (default `betas_fithrf_GLMdenoise_RR`), `NORM_SETTING` (`A` or `B`; Setting B blocked until CLIP audit) |
| **Scratch roots** | `MIRAGE_ABLATION_DATA_ROOT=$SCRATCH/data`, `MIRAGE_ABLATION_RUNS_ROOT=$SCRATCH/runs`, conda env `$SCRATCH/envs/track_b` |
| **Outputs** | `$SCRATCH/data/processed/betas_masked/subjNN/{perception_z_setting_a.h5,norm_stats_setting_a.npz,imagery_z.h5,imagery_mean16.npz}` (+ Setting B filenames when audit allows) |
| **Run records** | `$SCRATCH/runs/YYYYMMDD-s2-setting_a-subjNN/s2_report.json` (`pass: true`) |
| **Submit** | After home clone matches `origin/main`: `sbatch -D ~/scratch/comp30030-mirage-ablation --export=ALL,BETA_VERSION=betas_fithrf_GLMdenoise_RR,NORM_SETTING=A ~/comp30030-mirage-ablation/scripts/csf/s2_preprocess.sbatch` |
| **S1 dependency (optional)** | `sbatch --dependency=afterok:<S1_ARRAY_JOBID> ...` (production S1 parent **26268187** / **26268040** — see `runs/registry.yaml` → `s1_ingest_production`) |
| **CLI flags** | Jobscript passes `--overwrite` (since IP-3 commit `2bc1ad6`); idempotency requires all four artifacts before skip (`b9e2c7c`) |
| **Known failure** | Array **26271590** failed when `git pull --ff-only` broke on divergent home after **scp** deploy — reset home per § Home clone vs scratch before retry |

### T-031 / hf_selective_download (frozen HF weights, M1)

| Topic | Detail |
|-------|--------|
| **Prerequisite** | T-001 `track_b` conda env on scratch; HF token in `~/.cache/huggingface` on CSF home (**do not** set `HF_HOME` — only `HF_HUB_CACHE` on scratch) |
| **Script** | `~/comp30030-mirage-ablation/scripts/csf/hf_selective_download.sbatch` (`#SBATCH -p serial`, 12 h walltime) |
| **Scratch roots** | `MIRAGE_ABLATION_DATA_ROOT=$SCRATCH/data`, `HF_HUB_CACHE=$SCRATCH/data/frozen_weights/hf_hub_cache` (set by jobscript) |
| **Weight blobs** | `$SCRATCH/data/frozen_weights/mirage_hf/`, `mindeyev2/`, Hub cache under `hf_hub_cache/` |
| **Manifest JSON (authority)** | Written to **home clone** `~/comp30030-mirage-ablation/manifests/model_weights_manifest.json` by `s0_populate_manifests.py --weights-manifest` at job end; sha256 inputs come from scratch `data/frozen_weights/` via `MIRAGE_ABLATION_DATA_ROOT` |
| **Populate policy** | Run `--weights-manifest` only on CSF with `MIRAGE_ABLATION_DATA_ROOT=$SCRATCH/data` exported — never from laptop/Mac paths without that env (avoids overwriting populated CSF home with `empty`) |
| **Submit (full)** | `sbatch -D ~/scratch/comp30030-mirage-ablation ~/comp30030-mirage-ablation/scripts/csf/hf_selective_download.sbatch` |
| **Retry (probe + manifest only)** | After downloads succeeded: `HF_SKIP_DOWNLOAD=1 sbatch -D ~/scratch/comp30030-mirage-ablation ~/comp30030-mirage-ablation/scripts/csf/hf_selective_download.sbatch` (job **26271861** → **26272242** pattern) |
| **Log** | `$SCRATCH/runs/slurm-logs/hf-<JOBID>.out` |
| **Registry** | `runs/registry.yaml` → `jobs.hf_selective_t031_m1` (`weights_manifest`, `frozen_weights_root`, job **26272242**) |

### S3 production targets (`s3_targets.sbatch`, T-036)

| Topic | Detail |
|-------|--------|
| **Prerequisite** | T-031-M1 weights on scratch + populated **`~/comp30030-mirage-ablation/manifests/model_weights_manifest.json`** (HG-0 authority); IP-2 trial tables; D7 submodules **`third_party/MIRAGE`**, **`third_party/StableCascade`** |
| **Script** | `~/comp30030-mirage-ablation/scripts/csf/s3_targets.sbatch` (`#SBATCH -p gpuL`, `-G 1`, `--array=0-3`, 2-day walltime) |
| **Array → head map** | `0` → `image_cls`, `1` → `text`, `2` → `retrieval_hidden`, `3` → `vdvae` |
| **Env vars** | `MIRAGE_ABLATION_DATA_ROOT=$SCRATCH/data`, `MIRAGE_ABLATION_RUNS_ROOT=$SCRATCH/runs`, `HF_HUB_OFFLINE=1`, `HF_HUB_CACHE=$SCRATCH/data/frozen_weights/hf_hub_cache`, conda env `$SCRATCH/envs/track_b` (GPU / `INSTALL_GPU=1`) |
| **Home-clone git sync** | Before encode: copy populated **`model_weights_manifest.json`** to **`$SCRATCH/tmp/s3_targets_model_weights_manifest.backup`**; stash manifest if dirty; checkout dirty `embedders.py` / `track_b.lock`; `git pull --ff-only` (warn-continue on failure); `stash pop` if stashed; **always** restore manifest from scratch backup when backup exists |
| **Submit (full array)** | `sbatch -D ~/scratch/comp30030-mirage-ablation ~/comp30030-mirage-ablation/scripts/csf/s3_targets.sbatch` |
| **Finalize-only (one head)** | After encode complete but provenance/finalize failed (e.g. OOM on task 2): `sbatch -D ~/scratch/comp30030-mirage-ablation --array=2 ~/comp30030-mirage-ablation/scripts/csf/s3_targets.sbatch` with **`--resume`** (job **26281895** pattern @ **`ebecb34`**) |
| **CLI flags** | Production jobscript passes `--train-only`, `--resume`, `--determinism-probe` (high RSS on resume when encode already complete — prefer probe off for re-runs after T-032 gate) |
| **Outputs** | `$SCRATCH/data/processed/targets/{image_cls,text,retrieval_hidden,vdvae}.h5`, `index.parquet`, `targets_meta.json`; run record `$SCRATCH/runs/YYYYMMDD-s3-shared-train-only/` |
| **Recovery** | **Git pull fail:** reconcile home per stash/checkout pattern (**26276516**). **UTF-8 provenance fail after encode:** fix ≥ **`13984e3`**, resubmit with `--resume` (**26278489**). **Corrupt `vdvae.h5`:** remove partial file before resume if HDF5 open fails (**26277909** cancel). **OOM on finalize with full encode:** `--array=2` (or affected task id) only after **`ebecb34`** |
| **Registry** | `runs/registry.yaml` → `ip4_s3_targets_*`, `pipeline_order.IP-4_S3_targets` (`baseline_sha` **`500d7f2`**, `checkpoint_commit` **`ebecb34`**) |

### S4 production splits (`s4_splits.sbatch`, T-044)

| Topic | Detail |
|-------|--------|
| **Prerequisite** | IP-3 S2 Setting A + IP-4 S3 targets on scratch; populated weights manifest on home clone; HG-1 leakage review (investigator sign-off) before S5+ |
| **Script** | `~/comp30030-mirage-ablation/scripts/csf/s4_splits.sbatch` (`#SBATCH -p serial`, ~5 min typical) |
| **Env vars** | `MIRAGE_ABLATION_DATA_ROOT=$SCRATCH/data`, `MIRAGE_ABLATION_RUNS_ROOT=$SCRATCH/runs`; track_b env on scratch |
| **Submit** | `sbatch -D ~/scratch/comp30030-mirage-ablation ~/comp30030-mirage-ablation/scripts/csf/s4_splits.sbatch` |
| **Production job** | **26285151** `COMPLETED` `0:0` @ git **`fef1554`** (2026-12-10) |
| **Outputs** | `$SCRATCH/data/processed/splits/4c6f3f8ea8db/setting_a/` (`train_indices`, `test_index`, `tune_imagery_index`, `split_meta.json`); leakage run `$SCRATCH/runs/20261210-hg1-leakage-setting_a/` |
| **HG-1 packet (repo)** | `runs/20261210-s4-production/` |
| **Recovery** | Prior fails **26284427**–**26284751** (checklist/L9 bugs) — fixed on `fef1554` slice before green **26285151** |
| **Registry** | `runs/registry.yaml` → `ip5_s4_splits_production`, `pipeline_order.IP-5_S4_splits` (`checkpoint_commit` **`fef1554`**, remediation code **`1dd94ad`**) |

### Track A env + TA.1 verify-env (B8, M2 gate)

| Topic | Detail |
|-------|--------|
| **Env path** | `$SCRATCH/envs/track_a` (separate from `track_b`; Python **3.10** per MIRAGE `setup.sh`) |
| **Create env** | `sbatch -D ~/scratch/comp30030-mirage-ablation ~/comp30030-mirage-ablation/scripts/csf/create_track_a_env.sbatch` (`serial`, ~6 h walltime) |
| **Requirements** | `requirements-track-a.txt` + `requirements-track-a-gpu.txt` (pins from `third_party/MIRAGE/src/setup.sh` @ D7) |
| **Freeze** | Job writes `configs/environments/track_a.lock` on home clone — commit after COMPLETED |
| **TA.1** | `bash scripts/track_a_gate.sh --step verify-env` (checks `mirage_fork_commit`, notebook sha256, env imports; **GPU** via `nvidia-smi` on GPU steps) |
| **Paths** | `configs/track_a/paths.yaml` — scratch S1–S4 roots + `artifacts/reproduction_gate/mirage_notebook/` |
| **Notebooks** | `track_a/{Train,recon_inference_mi,final_evaluations_multi_mi}.ipynb` — logic frozen; path overrides only |
| **Production env job** | **26336152** `COMPLETED` `0:0` (~8m02s) @ git **`1d3ccab`** (2026-12-11); prior fails **26335044**–**26335921** (CLIP/setuptools/umap — fixed **`20cfb40`–`1d3ccab`**) |
| **Post-freeze lock** | Commit **`b78bd4e`** on `origin/main` |
| **TA.1 verify-env (CSF)** | **PASS** exit **0** — `runs/track_a_gate/verify-env-20261211T184547Z` |
| **Registry** | `runs/registry.yaml` → `tracks.A.track_a_env`, `milestones.M2_track_a_gate_pass` (blocked on TA.2–TA.5) |
| **TA.2–TA.5 preflight** | **BLOCKED** until `data/mirage_dataset` materialised + `imagery_stimuli_18.pt` on scratch (see B15 log) |
| **B15 materialise** | `sbatch -D ~/scratch/comp30030-mirage-ablation ~/comp30030-mirage-ablation/scripts/csf/track_a_materialise.sbatch` (`serial`, ~2 h) — runs `track_a_gate.sh --step materialise` then `preflight` |
| **B16 gate readiness** | **Required before TA.2+ gpuL:** `sbatch …/track_a_smoke.sbatch` (`serial`, ≤15 min) or `bash scripts/track_a_gate.sh --step smoke` — runs `verify-runtime` (import probes + notebook argv smoke through argparse cells) after preflight. Set `runs/registry.yaml` → `tracks.A.gate_readiness.smoke_pass: true` only after smoke job **COMPLETED** exit 0. **`execute-experiment` must not submit** train/inference/eval/gpu gate while `block_gpu_until_smoke: true` and `smoke_pass: false`. |
| **Env contract** | `source scripts/track_a_gate_env.sh` before any Track A python (all `track_a_*.sbatch`; `PYTHONPATH=$REPO:$MIRAGE/src`). Drivers: `python3 -m mirage_ablation.track_a.papermill_cli` / `verify_runtime`. |
| **B15 GPU chain** | After **`gate_readiness.smoke_pass`**: `track_a_train.sbatch` runs `slurm_resources --require train`, `verify-runtime`, preflight+train (`gpuL`, **`#SBATCH -G 2 --mem=240G`** per `train_resource_tier: gpuL_2gpu_240G`, `--array=0-3`) → `track_a_inference.sbatch` → `track_a_eval.sbatch` → **`aggregate-metrics`** → `track_a_gate.sbatch` (TA.5) |
| **TA.2 train RAM (B16.2)** | **gpuL**/**gpuA**: Slurm host RAM scales **~125 GB × requested GPUs** (1 GPU max **128760 MiB**; 2 GPU max **257520 MiB** — verified `sbatch --test-only` 2026-12-13). Pilots **26419488** (~10.7G default) and **26419888** (**120G**, MaxRSS **~110GB**) **OUT_OF_MEMORY** at Train cell **9/17**. Production tier **`gpuL_2gpu_240G`** (`-G 2`, `--mem=240G`); paper **512 GB** → **`gpuL_4gpu_500G`** or **`himem`** (no GPU) needs investigator approval. `slurm_resources --require train` **FAIL** on **1×gpuL** unless `ALLOW_TRACK_A_TRAIN_OVERCOMMIT=1`. **Do not** submit full `--array=0-3` until pilot **`--array=0-0` COMPLETED**. |
| **Stimuli** | Selective HF: `python scripts/csf/hf_selective_download.py --profiles track_a_stimuli` → `data/raw/nsd_imagery_hf/`; or `python -m mirage_ablation.track_a acquire-stimuli` (pins in `configs/track_a/paths.yaml` → `stimulus_assets`). Materialise copies into `data/mirage_dataset/nsddata_stimuli/stimuli/` or use `--external-stimuli-root`. |
| **Gate CLI** | `bash scripts/track_a_gate.sh --step preflight` · `python -m evaluation.reproduction_gate --track A --input $SCRATCH/artifacts/reproduction_gate/mirage_notebook/metrics/` |

**Later stages** still use **`multicore`**, **high-memory**, or **GPU** partitions for ingest, ridge, and diffusion (see execution plan § CSF3).
