# Investigation Report: T-014 pilot S1 `parity_session1` FAIL (job 26266949)

**Date:** 2026-12-10  
**Investigator:** AI-assisted  
**Status:** Complete  
**Scope:** Pilot ingest job **26266949** (subj01, v3 `betas_fithrf_GLMdenoise_RR`) — ingest and NaN checks OK; acceptance FAIL on `parity_session1` trials 0 / 374 / 749.

---

## 1. Problem Summary

- **Observed behaviour:** Slurm **26266949_1** completed perception ingest (~455 s for 40 sessions) but exited **`1:0`** because `mirage_ablation.ingest.s1_run` sets `pass: false` when `parity_session1.pass` is false. `runs/20261210-s1-shared-subj01/s1_report.json` on scratch: `nan_perception=0`, `nan_imagery=0`, `voxel_count=15724`, `perception_rows=30000`, `imagery_rows=720`; **`parity_session1.trials.{0,374,749}.match` all `false`**.
- **Expected behaviour:** Post-ingest parity on session 1 should confirm masked ÷300 vectors from session HDF5 match NIfTI reference slices (implementation plan R3 / T-012 acceptance; same intent as v3 format probe).
- **Impact:** **B14** array tasks 2–8 remain gated. Production-path artifacts were still atomically renamed to `data/processed/betas/subj01/` despite CLI FAIL (by design in `s1_run.py`), so numeric content should be audited via parity fix before trusting PASS bit.

---

## 2. Evidence Collected

| Area | Observation |
|------|-------------|
| **CSF artifacts** | `betas_session01.hdf5` and `.nii.gz` exist under `data/raw/nsd/betas/subj01/func1pt8mm/betas_fithrf_GLMdenoise_RR/`. Processed `perception.h5` ~1.8G, `imagery.h5` ~47M present. |
| **Raw layout (session 1)** | HDF5 `betas`: shape **`(750, 83, 104, 81)`**, `int16`, chunks `(750, 1, 1, 1)`. NIfTI shape **`(81, 104, 83, 750)`**, `int16`. Trials on HDF5 axis 0 vs NIfTI axis 3 — expected NSD pairing. |
| **Spatial equivalence** | `np.transpose(h5[t], (2,1,0))` equals `nii[..., t]` exactly (raw int16 **max abs diff 0.0**); matches v3 format probe `voxel_order: [2, 1, 0]` in registry `ip1_format_probe_v3`. |
| **Current parity helper** | `parity_check_session_trial` applies `_masked_trial_vector` with the **same** `mask.voxel_order (2,1,0)` to **both** HDF5 trial slice and NIfTI slice (`mirage_ablation/ingest/betas.py` L119–122). |
| **Failure magnitude** | Masked vector **max abs diff ~60.77** (÷300 scale) for trial 0 with current parity logic; **0.0** when HDF5 is axis-aligned to NIfTI then masked without re-transposing NIfTI. |
| **Production reader** | `iter_session_betas` → `_masked_beta_matrix` on full `(750, 83, 104, 81)` volume: row 0 matches NIfTI trial 0 masked with identity spatial layout (**max diff 0.0**). Ingest numerics are consistent with NIfTI reference. |
| **Version scope** | Same `parity_check_session_trial` **FAIL** on legacy **`betas_fithrf`** trial 0 on scratch — not v3-specific. |
| **Unit tests** | `test_hdf5_nifti_masked_match` uses synthetic HDF5/NIfTI with **aligned** layouts and `voxel_order=(0,1,2)` — does not exercise NSD’s HDF5-vs-NIfTI axis mismatch. |
| **Format probe vs parity** | `probe._infer_voxel_order` permutes **HDF5 only** until it matches NIfTI; parity permutes **both** — probe PASS does not imply parity PASS. |

---

## 3. Reproduction Attempt

- **Steps taken:** SSH `csf3` (BatchMode), `track_b` conda env, `MIRAGE_ABLATION_DATA_ROOT=~/scratch/comp30030-mirage-ablation/data`, import `mirage_ablation.ingest.betas` at repo commit **89e0a17**.
- **Result:** Reproduced `parity_check_session_trial(1, 1, betas_fithrf_GLMdenoise_RR, …, (0,374,749))` → `pass: false`. Confirmed corrected comparison (align HDF5 slice, mask NIfTI without extra transpose) → **all diffs 0.0** for trial 0; production row 0 matches NIfTI.
- **Not run:** Full array 2–8 ingest; unnecessary for this RCA.

---

## 4. Root Cause Analysis

### Primary Cause

**Execution issue — `parity_check_session_trial` applies MIRAGE flattening `voxel_order` to NIfTI slices that are already in NIfTI-native `(81, 104, 83)` layout**, while HDF5 slices require transpose `(2,1,0)` before that same flattening. Spatial data **do** match NSD’s paired HDF5/NIfTI files; the **check** double-handles NIfTI axes and reports false mismatch (~60.77 max on masked voxels). The **post–T-014 production reader** (`_masked_beta_matrix` on trial-first 4D HDF5) is **correct** and matches NIfTI.

### Supporting Evidence

- CSF numeric experiments (2026-12-10): spatial `transpose(h5[0], (2,1,0))` vs `nii[...,0]` → exact; `iter_session_betas` row 0 vs NIfTI-masked → exact; current parity NIfTI path → large diff.
- Fails identically on v2 and v3 beta trees → rules out v3 sync/pairing corruption.

### Confidence Level

**High** — reproduced on CSF with direct tensor comparisons; production ingest path independently matches NIfTI.

---

## 5. Issue Classification

| Category | Applicable? | Notes |
|----------|-------------|-------|
| Problem Definition | No | Contract is masked ÷300 agreement with MIRAGE/NIfTI reference; still valid. |
| Solution Design | No | Axis probe + HDF5-first ingest design is sound. |
| Implementation Plan | Partial | Plan expects parity at S1; did not spell out “permute HDF5 to NIfTI layout before mask” vs symmetric `voxel_order` (low impact once code fixed). |
| Execution | **Yes** | Bug in `parity_check_session_trial` only; tests did not cover NSD axis pairing. |
| Configuration / Environment | No | Files present and correctly paired. |

---

## 6. Unrecorded or Unexpected Behaviour

| Finding | Why It Matters |
|---------|----------------|
| CLI FAIL still `os.replace` processed HDF5/parquet/mask | Operators may see good artifacts + `pass: false`; gate is report bit, not file absence. |
| v3 format probe PASS while S1 parity FAIL | Probe and parity use **different** axis logic; registry `validation_pass: true` is not sufficient for B14. |
| Parity fail on v2 as well | Suggests parity gate would have failed any time it ran on real NSD (not introduced by per-session HDF5 read fix). |

---

## 7. Recommended Next Step

**Recommended subagent:** `execute-implementation-plan`

**Action (minimal fix — pick one, prefer A):**

1. **A (recommended):** Fix `parity_check_session_trial` so NIfTI slices use **identity** spatial flattening `(0,1,0)` / no extra transpose, while HDF5 slices use existing `_masked_trial_vector` (which already aligns to NIfTI-native layout). Alternatively compare `iter_session_betas` row `t` to NIfTI trial `t` — same contract as production ingest.
2. **B:** Add unit test with NSD-realistic shapes: HDF5 `(T, a,b,c)` vs NIfTI `(c,b,a,T)`, int16, chunks `(T,1,1,1)`; assert parity PASS after fix.
3. Re-run **T-014 pilot subj01 only**; expect `parity_session1.pass: true` and Slurm `0:0`; then ungate array 2–8.

**Do not waive NIfTI parity for v3** — reference agreement holds once the check is fixed; waiving would hide a real regression detector.

**Living docs (parent/orchestrator, not investigator):** After fix, update implementation execution log active blocker (parity RCA → fix deployed), `runs/registry.yaml` T-014 entry, and `runs/execution_log.md`.

---

## 8. Alternative Hypotheses (if applicable)

| Hypothesis | Why Not Primary Cause |
|------------|------------------------|
| Wrong HDF5/NIfTI file pairing on scratch | Spatial transpose test raw diff 0.0 |
| NSD v3 HDF5 ≠ NIfTI content | Same after correct axis alignment |
| `voxel_order` regression in production reader | `iter_session_betas` matches NIfTI exactly |
| ÷300 or dtype mishandling | int16 both sides; scaled diffs 0.0 under correct paths |

---

## 9. Open Questions

- Should `s1_run` refuse `os.replace` when `pass: false`? (Product decision; separate from parity math.)
- Did any earlier S1 job on real data reach parity before T-014 I/O fix? (Historically masked by OOM/slowness.)

---

## 10. Final Assessment

- Root cause identified: **Yes**
- Requires upstream changes: **No** (implementation fix only)
- Requires re-execution: **Yes** — one subj01 pilot rerun after parity fix to clear B14 gate

### Notes

Hypothesis mapping for parent RCA:(a) **parity check bug** ✓; (b) pairing ✗; (c) v3 contract ✗; (d) voxel_order in **reader** ✗ (reader OK; parity misapplied order on NIfTI).