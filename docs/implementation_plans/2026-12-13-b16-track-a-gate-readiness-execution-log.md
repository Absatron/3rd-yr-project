# B16 — Track A S12 preventative gate hardening — execution log

**Started:** 2026-12-13  
**Document version:** v1.1 (documentation reconciliation 2026-12-13)  
**Implementation slice:** **COMPLETE** @ IQG **PASS** (`aa60af4`); smoke **26419361** — [PIR](../../post_implementation_reviews/2026-12-13-perception-imagery-latent-ablation-b16-track-a-gate-readiness-review.md)  
**Operations still open:** pilot train successor after **26419488** **OOM** (`--mem=120G` policy @ CSF ~125G/GPU cap); full TA.2–TA.5 chain — route **`execute-experiment`**  
**Mandate:** Investigator 2026-12-13 — stop reactive GPU fix cycles; fail-fast before `gpuL`.

## Baseline

| Field | Value |
|-------|--------|
| `baseline_sha` | `47fe4bb9b65226b082ba8aa35618bef7576000f4` |
| `parent_slice` | B15 gate enablement |
| `failure_context` | Jobs 26417372 (PYTHONPATH), 26418572 (Train.ipynb SystemExit 2 @ argparse) |

## IQG-style self-check (B16)

- [x] Single env contract sourced by gate + sbatch (`scripts/track_a_gate_env.sh`)
- [x] `verify-runtime` step (imports + papermill argv smoke through cell indices @ D7)
- [x] `track_a_smoke.sbatch` (serial) + registry `gate_readiness`
- [x] GPU sbatch runs `verify-runtime` before papermill
- [x] Laptop unit tests (`tests/unit/test_track_a_gate_env.py`)
- [x] CSF smoke **PASS** + registry `smoke_pass: true` (job **26419361**)
- [ ] CSF pilot train **PASS** on **gpuL --mem=120G** (cell 9+ ridge; successor to **26419488** OOM; retry **26419888** when complete)

## Task outcomes

### T-B16-1 — Gate env contract

- **Status:** PASS (laptop)
- **Artifacts:** `scripts/track_a_gate_env.sh`, `mirage_ablation/track_a/gate_env.py`
- **Verification:** pytest `test_gate_pythonpath_*`, `test_apply_gate_pythonpath_*`

### T-B16-2 — `python -m` drivers + notebook runner

- **Status:** PASS
- **Artifacts:** `mirage_ablation/track_a/notebook_runner.py`, `papermill_cli.py`; shim `scripts/track_a_papermill.py`
- **Verification:** pytest `test_build_jupyter_args_*`, `test_prepare_notebook_copy_*`

### T-B16-3 — `verify-runtime` / `smoke`

- **Status:** **PASS** (code + CSF smoke **26419361** `0:0` @ `ba33483`)
- **Artifacts:** `mirage_ablation/track_a/verify_runtime.py`; `track_a_gate.sh --step verify-runtime|smoke`
- **Smoke cells:** train **0–4** (argparse, Train.ipynb @ D7); inference/eval **0–2**

### T-B16-4 — Slurm policy

- **Status:** PASS (repo)
- **Artifacts:** `track_a_{train,inference,eval,materialise,gate}.sbatch` source `track_a_gate_env.sh`; train runs `verify-runtime` before GPU

### T-B16-5 — Registry + docs

- **Status:** PASS
- **Artifacts:** `runs/registry.yaml` → `gate_readiness`; `docs/CSF/csf-environment.md`; `runs/execution_log.md`

### T-B16-6 — CSF verification

- **Status:** **Smoke-complete** (B16 IQG criterion met); **pilot-open** — **26419488** **OUT_OF_MEMORY** recorded below; successor pilot pending **COMPLETED**

## Deviations

| ID | Change | Rationale |
|----|--------|-----------|
| D-B16-1 | `build_jupyter_args(train)` drops `--batch_size` / `--no-multi_subject` | Smoke job **26419147** proved Train.ipynb @ D7 argparse lacks those flags; legacy MIRAGE interactive template only. Not a notebook edit. |

## CSF evidence (append-only)

| When | Action | Job ID | Outcome |
|------|--------|--------|---------|
| 2026-12-13 | smoke (pre-argfix) | 26419147 | **FAILED** 1:0 — train smoke `unrecognized arguments: --batch_size --no-multi_subject` |
| 2026-12-13 | scancel chain deps | 26418573, 26418574, 26418576 | **CANCELLED** |
| 2026-12-13 | smoke post-argfix @ `ba33483` | 26419361 | **COMPLETED** 0:0 (~2m40s) |
| 2026-12-13 | pilot train subj1 | 26419488 | **OUT_OF_MEMORY** `0:125` ~5m34s — default gpuL **10730M**; kernel died **cell 9/17** (ridge); `oom_kill` in log |
| 2026-12-13 | train RAM policy | — | `#SBATCH --mem=120G` (CSF ~125G/GPU) + `slurm_resources`; registry `train_slurm_policy` |
| 2026-12-13 | pilot train subj1 (retry) | 26419888 | **SUBMITTED** `--array=0-0` `mem=120G` **RUNNING** |

## Ad-hoc — pilot OOM resource policy (2026-12-13)

**Trigger:** Job **26419488_0** **OUT_OF_MEMORY** after argparse/smoke cells; ridge training RAM class failure (not argparse).

| Change | Rationale |
|--------|-----------|
| `track_a_train.sbatch` **`--mem=120G`** on **gpuL** | CSF caps **~125G**/GPU (480G sbatch rejected); MIRAGE paper 512G; MaxRSS ~11G hit 10.7G default |
| `mirage_ablation/track_a/slurm_resources.py` | FAIL submit below **450G** MiB equivalent inside Slurm |
| `docs/CSF/csf-environment.md` TA.2 RAM row | Operator-facing policy |

**Next:** Pilot resubmit `--array=0-0` only; **no** full `--array=0-3` until pilot **COMPLETED**.

## Verdict

**PARTIAL COMPLETE** — smoke **PASS**; pilot **26419488** **OOM** (remediated policy); successor pilot pending **COMPLETED**.

## Files touched (slice)

`scripts/track_a_gate_env.sh`, `scripts/track_a_gate.sh`, `mirage_ablation/track_a/{gate_env,notebook_runner,papermill_cli,verify_runtime}.py`, `scripts/csf/track_a_*.sbatch`, `configs/environments/track_a.lock`, `tests/unit/test_track_a_gate_env.py`, living docs.

## Checkpoint commits

`fdd6dc9` B16 gate hardening · `52872ea` train arg fix · `ba33483` execution log · `3e90441` smoke registry · `aa60af4` IQG PASS + registry `b16_iqg`.

## Reconciliation Change Log

| Version | Date | Change | Classification | Source |
|---|---|---|---|---|
| v1.1 | 2026-12-13 | T-B16-3 CSF smoke **PASS**; T-B16-6 smoke-complete / pilot-open; checkpoint commits through `aa60af4` | Correction / Clarification | [PIR 2026-12-13 B16](../../post_implementation_reviews/2026-12-13-perception-imagery-latent-ablation-b16-track-a-gate-readiness-review.md) §8 |