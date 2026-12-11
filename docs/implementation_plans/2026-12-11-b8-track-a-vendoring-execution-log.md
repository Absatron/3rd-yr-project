# B8 Track A vendoring — execution log

**Study:** `perception-imagery-latent-ablation`  
**Authority:** execution plan TA.1 scaffold + study execution log item B8  
**Started:** 2026-12-11  
**Verdict:** **COMPLETE** (scaffold; M2 gate not run)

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

1. Commit + push B8 slice to `origin/main`
2. **`implementation-quality-gate`** (4a–4c) on B8 file list
3. CSF: `sbatch create_track_a_env.sbatch` → TA.1 PASS → route **`execute-experiment`** for TA.2–TA.5