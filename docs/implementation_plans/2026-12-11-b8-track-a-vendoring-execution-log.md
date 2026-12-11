# B8 Track A vendoring — execution log

**Study:** `perception-imagery-latent-ablation`  
**Authority:** execution plan TA.1 scaffold + study execution log item B8  
**Started:** 2026-12-11  
**Verdict:** **COMPLETE** (scaffold + IQG remediation; M2 / full TA.1 still pending CSF env)  
**Checkpoint commits:** scaffold `e901de5`; remediation `28bbecc`; IQG re-gate **PASS** (`docs/quality_gates/2026-12-11-b8-track-a-vendoring-implementation-quality-gate-rerun.md`)  
**Post-implementation review:** `post_implementation_reviews/2026-12-11-perception-imagery-latent-ablation-b8-track-a-vendoring-review.md` (acceptable with reconciliation)

## Slice boundary

| Field | Value |
|-------|--------|
| `baseline_sha` | `a86fbd3b8ca49fc30bbdfda4962c2aa6855cc4c1` |
| `mirage_fork_commit` | `7dbc13fb888df0845ea40c4a8c7375cf0bce626f` |

## Tasks

### T-B8-1 — Vendor notebooks

- **Status:** PASS
- **Artifacts:** `track_a/Train.ipynb`, `recon_inference_mi.ipynb`, `final_evaluations_multi_mi.ipynb`, `VENDORED.json`, `README.md`
- **Verification:** sha256 identical to `third_party/MIRAGE/src` at D7

### T-B8-2 — paths.yaml

- **Status:** PASS
- **Artifact:** `configs/track_a/paths.yaml`

### T-B8-3 — track_a_gate.sh verify-env

- **Status:** PASS (expected laptop outcome: missing env)
- **Evidence:** `runs/track_a_gate/verify-env-*.log`; exit code **2** `MISSING_ENV`

### T-B8-4 — Track A env scaffold

- **Status:** PASS
- **Artifacts:** `requirements-track-a.txt`, `requirements-track-a-gpu.txt`, `configs/environments/track_a.lock` (pre-freeze), `scripts/csf/create_track_a_env.sbatch`

### T-B8-5 — Living documentation

- **Status:** PASS
- **Updates:** `runs/registry.yaml`, `runs/execution_log.md`, study execution log, `docs/CSF/csf-environment.md`, `implementation_plans/...-s1-s4-ingest-execution-log.md` § B8

## System acceptance (B8 scope)

| Criterion | Result |
|-----------|--------|
| Notebooks vendored unchanged @ D7 | PASS |
| verify-env fails clearly without env | PASS |
| Registry B8 blocker resolved | PASS |
| No TA.2–TA.5 execution | PASS (out of scope) |

## Recommended next steps

1. ~~IQG scaffold + remediation~~ — **PASS** (2026-12-11)
2. CSF: `sbatch create_track_a_env.sbatch` → commit post-freeze `track_a.lock` → `verify-env` PASS on CSF
3. Route **`execute-experiment`** for TA.2–TA.5 (**M2** / **HG-2**)

## Ad-hoc IQG remediation (2026-12-11)

**Trigger:** `docs/quality_gates/2026-12-11-b8-track-a-vendoring-implementation-quality-gate.md` **FAIL** (4b High ×2).

| Fix | Artifact | Verification |
|-----|----------|--------------|
| High #1 post-freeze `track_a.lock` enforcement | `scripts/track_a_lock_verify.py`, `scripts/track_a_gate.sh` | `pytest tests/unit/test_track_a_lock_verify.py` **3 passed**; laptop `verify-env` exit **2** `MISSING_ENV` (unchanged) |
| High #2 torch/xformers install order | `scripts/csf/create_track_a_env.sbatch`, `requirements-track-a*.txt` | GPU tranche before CPU reqs; `xformers` moved to GPU file after pinned `torch==2.1.0` |
| Recommended VCS pin | `requirements-track-a-gpu.txt` | CLIP `@a1d071733d7111c9c014f024669f959182114e33` (MIRAGE `src/requirements.txt`) |

**CSF `create_track_a_env.sbatch`:** not submitted this remediation turn (laptop-only verification).

**Remediation commit:** `28bbecc` (`runs/registry.yaml` → `tracks.A.b8_iqg.remediation_commit`).

**IQG re-gate:** **PASS** — `docs/quality_gates/2026-12-11-b8-track-a-vendoring-implementation-quality-gate-rerun.md` (`e901de5..28bbecc`). **Next:** CSF env job + post-freeze `verify-env`.