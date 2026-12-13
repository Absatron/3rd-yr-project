# B16 — Track A S12 preventative gate hardening — execution log

**Started:** 2026-12-13  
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
- [ ] CSF pilot train **26419488** `--array=0-0` **PASS** (cell 3+; in flight)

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

- **Status:** PASS (code); CSF pending
- **Artifacts:** `mirage_ablation/track_a/verify_runtime.py`; `track_a_gate.sh --step verify-runtime|smoke`
- **Smoke cells:** train **0–4** (argparse, Train.ipynb @ D7); inference/eval **0–2**

### T-B16-4 — Slurm policy

- **Status:** PASS (repo)
- **Artifacts:** `track_a_{train,inference,eval,materialise,gate}.sbatch` source `track_a_gate_env.sh`; train runs `verify-runtime` before GPU

### T-B16-5 — Registry + docs

- **Status:** PASS
- **Artifacts:** `runs/registry.yaml` → `gate_readiness`; `docs/CSF/csf-environment.md`; `runs/execution_log.md`

### T-B16-6 — CSF verification

- **Status:** INCOMPLETE until smoke + pilot recorded below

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
| 2026-12-13 | pilot train subj1 | 26419488 | **SUBMITTED** `--array=0-0` |

## Verdict

**PARTIAL COMPLETE** — smoke **PASS**; pilot train **26419488** pending GPU proof beyond argparse cells.

## Files touched (slice)

`scripts/track_a_gate_env.sh`, `scripts/track_a_gate.sh`, `mirage_ablation/track_a/{gate_env,notebook_runner,papermill_cli,verify_runtime}.py`, `scripts/csf/track_a_*.sbatch`, `configs/environments/track_a.lock`, `tests/unit/test_track_a_gate_env.py`, living docs.

## Checkpoint commits

`fdd6dc9` B16 gate hardening · `52872ea` train arg fix · `ba33483` execution log.