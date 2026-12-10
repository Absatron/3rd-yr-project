# Investigation Report: T-014 pilot S1 ingest extreme slowness (job 26207001)

**Date:** 2026-12-10  
**Investigator:** AI-assisted  
**Status:** Complete  
**Scope:** Cancelled T-014 pilot (subj01, job **26207001**, ~19h RUNNING); prior serial OOM (**26206673**); `mirage_ablation/ingest/betas.py` / `s1_run.py` vs MIRAGE `src/utils.py`.

---

## 1. Problem Summary

- **Observed behaviour:**
  - **26206673** (`serial`, default `s1_ingest.sbatch`): **OUT_OF_MEMORY** after **~1:50**; Slurm `oom_kill`; MaxRSS batch step **~182 MB** reported.
  - **26207001** (`multicore_small -n 4`, **16G**): **No OOM**; **CANCELLED** by investigator after **19:21:54** elapsed; Slurm log shows only `git pull` then cancel line (no in-process logging).
  - Scratch artifact **`perception.h5.tmp` ~903 MB** (mtime **2026-12-10 12:18**, ~37 min before cancel); expected final **`perception.h5`** ~**1.7–1.9 GB** for subj01 (40×750 trials × ~13–16k voxels × float32).
  - Job **was making forward progress** (file size and mtime), not a static hang.
  - Post-cancel: `h5py` cannot open `perception.h5.tmp` — **`OSError: bad object header version number`** (unclean close on kill).
- **Expected behaviour:** Full-subject S1 ingest completes in **hours per subject** (investigator/plan expectation), within **`1-0` walltime**, with **`s1_report.json` PASS** and atomic rename to `perception.h5`.
- **Impact:** **B14 / T-014** blocked; pilot cannot gate array tasks 2–8; ~19 cluster-hours lost on subj01 partial perception write only (imagery + NaN check + parity never reached).

---

## 2. Evidence Collected

| Area | Observation |
|------|-------------|
| **Implementation** | `iter_session_betas` loops `for t in range(n_trials): chunk[t] = _masked_trial_vector(np.asarray(betas[t]), mask)` (`mirage_ablation/ingest/betas.py` L77–78). Same pattern in `read_imagery_betas` (L92–93). `s1_run.py` writes perception with `ds[out_row:out_row+n] = chunk` then **`nan_perception = np.isnan(np.asarray(f["betas"])).sum()`** (L199–200) — full-matrix RAM load at end. |
| **Source data layout (CSF)** | `betas_session01.hdf5` (v3): shape **`(750, 83, 104, 81)`**, dtype **`int16`**, HDF5 **`chunks=(750, 1, 1, 1)`**, compression **`None`**. Each on-disk chunk is **750 trials × one voxel**; a single-trial slice `betas[t]` touches **~83×104×81 ≈ 699k chunks** per trial. |
| **Slurm / artifacts** | `sacct`: **26207001_1** CANCELLED, batch MaxRSS **~4.6 GB** (`4737488K`), elapsed **19:21:54**. `perception.h5.tmp` **903M**; companion `*.parquet.tmp`, `mask.tmp.npz` from **2026-12-09 17:34** (job start). Log: no Python progress lines. |
| **Design / contract** | T-012 specifies generator streaming “one session at a time” and memory cap (`implementation_plan` § T-012). R3/R4: mask `nsdgeneral==1`, ÷300, MIRAGE-aligned numerics; D3 allows Track B HDF5 layout if logical contract + parity hold (`AGENTS.md`). |
| **MIRAGE reference** | [`read_betas`](https://github.com/MedARC-AI/MIRAGE/blob/main/src/utils.py): **`nb.load(...).get_fdata()`** loads **entire session 4D volume** once. `create_whole_region_unnormalized` reshapes to `(n_voxels, n_trials)` and loops trials **in memory**. Preprocessing saves `.pt` tensors; `load_nsd` consumes those, not per-trial GLMsingle HDF5 during training. |

---

## 3. Reproduction Attempt

- **Steps taken:**
  - Code review of ingest path and `s1_ingest.sbatch`.
  - CSF: `sacct`, `ls -lh` on scratch outputs; `h5py` inspect source session01 HDF5 (conda env on CSF).
  - Attempted read of partial `perception.h5.tmp` after cancel.
- **Result:**
  - Source chunk layout confirmed (**`(750, 1, 1, 1)`**).
  - Partial output **unreadable** after cancel (corrupt HDF5 superblock).
  - Did **not** re-run full S1 on CSF (multi-hour); static analysis + file growth + chunk geometry suffice to explain observed rate.
- **Back-of-envelope:**
  - **30,000** perception trials/subj01 × **~699k** source chunks/trial ⇒ **~2.1×10¹⁰** chunk read/decode operations if implementation stays per-trial — consistent with **~50% file size in ~19h** and projected **>1 day** for perception alone, before imagery and full-array NaN pass.

---

## 4. Root Cause Analysis

### Primary Cause

**Execution / implementation performance defect:** per-trial HDF5 indexing (`betas[t]`) is **incompatible** with GLMsingle NSD beta files’ **voxel-major chunking** `(750, 1, 1, 1)`. This is **not** a network hang and **not** “correct” walltime for production; it is **algorithmic I/O amplification** on a valid but costly read pattern.

The T-012 generator design (cap RAM by one session) is **sound for intent** but **incomplete** relative to real v3 HDF5 layout: the fix is **session-level (or large batch) read + vectorized mask/scale**, not 30k single-trial random chunk walks.

### Supporting Evidence

- Pilot progressed (~903 MB / ~1.8 GB) over ~19h → active CPU/I/O, not deadlock.
- MIRAGE loads **full sessions** (NIfTI `get_fdata` or equivalent), matching fast path for the same numerics.
- `s1_probe` uses the same `betas[t]` pattern for a **few** trials — acceptable for probe, misleading as proof of full-subject performance.
- End-of-run **`np.asarray(f["betas"])`** NaN check will add **~1.8 GB+ RAM** and is a **secondary risk** for `serial` (OOM **26206673**) if the job ever reached that phase; pilot on 16G would survive perception write but NaN pass remains fragile on smaller partitions.

### Confidence Level

**High** on slowness mechanism (chunk layout + per-trial reads).  
**Medium** on exact serial OOM trigger at 1:50 (early phase; multiple contributors possible: partition limit, peak HDF5 cache, or other startup allocations — not fully isolated).

---

## 5. Issue Classification

| Category | Applicable? | Notes |
|----------|-------------|-------|
| Problem Definition | No | Requirements (S1 outputs, MIRAGE numerics) are clear. |
| Solution Design | Partial | D3 HDF5 vs MIRAGE `.pt` is intentional; design did not prescribe per-trial reads. |
| Implementation Plan | Partial | T-012 “generator only” + no performance acceptance on real v3 layout; T-014 assumes hours/subject without I/O model. |
| Execution | **Yes (primary)** | `betas.py` read strategy on real GLMsingle HDF5. |
| Configuration / Environment | Partial | Serial OOM led to multicore retry (appropriate); walltime `1-0` insufficient at current performance. |

---

## 6. Unrecorded or Unexpected Behaviour

| Finding | Why It Matters |
|---------|----------------|
| GLMsingle v3 HDF5 **chunks `(750,1,1,1)`** | Explains orders-of-magnitude slowdown vs MIRAGE session loads; absent from T-012/T-013 acceptance text. |
| No session/progress logging in S1 CLI | Slurm logs look “idle” after `git pull`; ops cannot distinguish hang vs slow write. |
| Killed job leaves **corrupt `perception.h5.tmp`** | HDF5 not finalized; must not treat partial file as valid input. |
| T-012 memory test uses **tiny synthetic HDF5** (default chunking) | Unit tests do not catch production I/O pathology. |

---

## 7. Recommended Next Step

**Recommended subagent:** `execute-implementation-plan`

**Action (minimal fix scope — map to tasks):**

1. **T-012 (betas reader):** Replace per-trial loop with **one read per session**:
   - e.g. `vol = np.asarray(betas[...])` or read aligned with on-disk chunks (full `(750,H,W,D)` then vectorized `transpose` + `flat_index` mask + ÷300).
   - Mirror in `read_imagery_betas`.
   - Keep **parity** API (`parity_check_session_trial`) valid; add/keep test that synthetic + **documented** chunk layout still matches NIfTI.
2. **T-013 (S1 writer):** 
   - **Chunked NaN scan** on output datasets (e.g. 64-row slices), not `np.asarray(f["betas"])`.
   - **Progress logging** per session (`stderr`: subject, session, rows_written, elapsed) for Slurm tails.
3. **T-014 pilot rerun:**
   - `sbatch` with **`multicore_small -n 4`** and **≥16G** (per plan OOM guidance) until bench confirms runtime on one subject.
   - **Delete** stale `data/processed/betas/subj01/*.tmp` before rerun (see §8) — especially corrupt `perception.h5.tmp`.
   - Append **`## Ad-hoc changes (pilot)`** on implementation execution log with link to this report.
4. **Optional bench:** Short CSF job: time **one session** old vs new reader (subj01 session 1) before full pilot.

**Not required for S12 logical contract:** Matching MIRAGE’s **NIfTI `get_fdata`** transport exactly; required is **identical masked ÷300 vectors** (R3, existing parity probes on trials 0/374/749).

**MIRAGE comparison summary (Q2):**

| Aspect | MIRAGE (`utils.py`) | Track B (current) | S12 / R3 contract |
|--------|---------------------|-------------------|-------------------|
| Session load | Full 4D volume per session (`get_fdata`) | Per-trial `betas[t]` | Output rows must match trial order + mask + ÷300 |
| Mask | `nsdgeneral==1`, `nan_to_num` | Same (`load_nsdgeneral`) | Must match |
| Scale | ÷300 on beta values | Same (`SCALE_DIVISOR`) | Must match |
| Storage | Prebuilt `.pt` / whole-brain tensors | Per-subject `perception.h5` (D3) | Track A consumes z-scored HDF5 later (`load_nsd(betas=…)`) |
| Imagery | `create_whole_region_imagery_*` from HDF5/mat | `read_imagery_betas` per-trial loop | Same numerics; same I/O fix needed |

---

## 8. Alternative Hypotheses (if applicable)

| Hypothesis | Why Not Primary Cause |
|------------|------------------------|
| NFS / scratch hung I/O | File grew steadily to 903 MB over ~19h. |
| Wrong beta version / corrupt source | v3 probe **26197737** PASS; session01 opens and has expected shape. |
| Job stuck in `git pull` | Pull completed at cancel time; beta tmp mtime shows long post-pull activity. |
| Multicore `-n 4` unused | Python ingest is single-process; extra CPUs do not fix HDF5 read pattern (only RAM headroom helped). |

---

## 9. Open Questions

- Exact **filled row count** in partial `perception.h5.tmp` unavailable without repair or re-derive from size (~50% plausible).
- Whether **`serial` OOM** was exclusively pre-write startup vs latent full-array path — low priority if production uses multicore + reader fix.

---

## 10. Final Assessment

### Q1 — Root cause?

**Performance / implementation I/O bug** on real GLMsingle HDF5 layout — **not** a hang, **not** acceptable “correct design” walltime.

### Q3 — Minimal fix scope?

Session-batch read + vectorized mask; chunked NaN check; progress logging — under **T-012 / T-013**, then **T-014** pilot rerun via **`execute-implementation-plan`**.

### Q4 — Delete partial `perception.h5.tmp` before rerun?

**Yes, recommended.** File is **corrupt** for readers after unclean cancel. Safe practice: remove **all** `data/processed/betas/subj01/*.tmp` from the aborted pilot before rerun. A new run opens `perception.h5.tmp` with mode `"w"` (truncates), but deleting avoids confusion and reclaims **~903 MB**.

- Root cause identified: **Yes**
- Requires upstream changes: **No** (no D1/D3 science change)
- Requires re-execution: **Yes** (T-014 pilot after code fix)

### Notes

- Authority: [MIRAGE `src/utils.py`](https://github.com/MedARC-AI/MIRAGE/blob/main/src/utils.py) (`read_betas`, `create_whole_region_unnormalized`).
- CSF evidence collected **2026-12-10** via BatchMode SSH (`job 26207001`, scratch paths under `~/scratch/comp30030-mirage-ablation`).