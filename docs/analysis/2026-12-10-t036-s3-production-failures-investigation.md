# Investigation Report: T-036 S3 production array failures (26276516, 26277909)

**Date:** 2026-12-10  
**Investigator:** AI-assisted  
**Status:** Complete  
**Scope:** IP-4 Phase 3 task **T-036** (`scripts/csf/s3_targets.sbatch`); Slurm arrays **26276516** (fast fail) and **26277909** (post-encode bookkeeping fail per parent evidence).

---

## 1. Problem Summary

- **Observed behaviour:**
  - Array **26276516**: all four tasks **FAILED** `1:0` within **1–4 s** (no GPU encode).
  - Array **26277909** (retry @ `0784c15`): tasks **0–1** **FAILED** after substantial GPU work (`image_cls` ~16 min, `text` ~5 min); traceback in `mirage_ablation/targets/cli.py` → `new_run_record` → `mirage_ablation/provenance.py` `_load_registry` → `reg_path.read_text()` with `UnicodeDecodeError: 'ascii' codec can't decode byte 0xe2 in position 22`. Tasks **2–3** were still **RUNNING** at check time (same failure mode likely at end of encode).
  - **T-032** CSF GPU pytest (**26276444**) **PASSED** (embedder integration only).
- **Expected behaviour:** Per implementation plan **T-036** acceptance: four array tasks **COMPLETED** `0:0`; real-data **T-034** criteria met; run records written under scratch runs root.
- **Impact:** Production S3 target HDF5 outputs may be partial or complete per head but **lack valid run records** and **T-034 real-data acceptance stays OPEN**; wasted GPU time (~21+ min per failed head before bookkeeping failure); IP-4 slice cannot close for PIR/IQG.

---

## 2. Evidence Collected

| Area | Observation |
|------|-------------|
| **Implementation plan** | **T-036** (`implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-implementation-plan.md` § T-036): `s3_targets.sbatch`, array `0-3` → heads, `HF_HUB_OFFLINE=1`, `--resume`, acceptance = 4× `COMPLETED 0:0` + T-034 real-data + run records. |
| **Execution log** | IP-4 slice boundary `baseline_sha` `33c02d5`, `checkpoint_commit` `500d7f2`; T-036 **RUNNING/FAILED** narrative; deviations: CSF scp hotfix on `embedders.py` before `876d9d9`; remediation commit **`0784c15`** for sbatch git sync (`implementation_plans/…-execution-log.md` § T-036). |
| **Operational procedure** | `scripts/csf/s3_targets.sbatch`: `set -euo pipefail`, manifest stash, checkout of hotfix paths, `git pull --ff-only` (warn-continue), submodules, `conda activate`, `python -m mirage_ablation.targets.cli --stage S3 --train-only --head … --resume`. Prior version used bare `git pull` under `set -e` (26276516). |
| **Code — failure B** | `mirage_ablation/provenance.py` L84–88: `_load_registry()` uses `reg_path.read_text()` with **no** `encoding=` argument. |
| **Config — failure B** | `runs/registry.yaml` L1 comment contains UTF-8 **em dash** (`—`, bytes `e2 80 94`); byte **0xe2** at **position 22** matches `# Experiment registry —`. |
| **Code — call chain** | `targets/cli.py` `main()` calls `verify_manifest_hashes()` (also `_load_registry`) then `run_s3()`; success path calls `new_run_record()` (second `_load_registry`) before `write_run_record()`. |
| **Tests** | `tests/integration/test_embedders_gpu.py`: GPU encode smoke only — **does not** invoke S3 CLI run-record path with committed `registry.yaml`. `tests/unit/test_s3_targets_cli.py` copies registry via `yaml.dump(reg)` (drops UTF-8 comments) into fixtures. `tests/unit/test_provenance.py`: synthetic ASCII-only registry fixtures. |
| **Local reproduction** | `PYTHONUTF8=0 LC_ALL=C LANG=C python3 -c "…registry.yaml…read_text()"` → **identical** `UnicodeDecodeError` at byte `0xe2` position 22 (High confidence for locale-sensitive read). |

---

## 3. Failure mapping (workflow artifacts)

| Slurm / symptom | Plan task | Module / artifact | Procedure / cause class |
|-----------------|-----------|-------------------|-------------------------|
| **26276516** — all tasks ~1–4 s, exit `1:0`, abort at git sync | **T-036** | `scripts/csf/s3_targets.sbatch` (git pull block); dirty CSF home: `mirage_ablation/mirage_compat/embedders.py`, `configs/environments/track_b.lock`, `manifests/model_weights_manifest.json` | **Execution + configuration:** `set -e` + `git pull` on uncommitted/scp hotfix tree (logged IP-4 deviation). **Remediated** on `origin/main` by **`0784c15`** (stash manifest, checkout known paths, `pull --ff-only` warn-continue). |
| **26277909** — GPU encode completes, fail at `new_run_record` / `_load_registry` | **T-036** (acceptance **T-034** run record) | `mirage_ablation/provenance.py` `_load_registry`; consumer `mirage_ablation/targets/cli.py` `run_s3` | **Implementation defect** (missing explicit UTF-8 on registry read) **×** **environment** (CSF worker default **US-ASCII** / `PYTHONUTF8=0` per parent). Living doc `runs/registry.yaml` uses UTF-8 punctuation in comments. |
| **T-032 PASS** (26276444) — no contradictory signal | **T-032** | `tests/integration/test_embedders_gpu.py`, `mirage_ablation/mirage_compat/embedders.py` | **Operational gate gap:** T-032 validates weights + forward pass, not Slurm-locale registry I/O on production CLI exit path. |

---

## 4. Reproduction Attempt

- **Steps taken:** Local `Path.read_text()` on committed `runs/registry.yaml` under `PYTHONUTF8=0 LC_ALL=C LANG=C` (preferred encoding `US-ASCII`).
- **Result:** **Reproduced** — same `UnicodeDecodeError` as Slurm traceback.
- **Full S3 GPU encode:** Not reproduced locally (needs CSF data/GPU); bookkeeping failure is reproducible without GPU.

**Note:** Static analysis shows `verify_manifest_hashes()` at CLI **startup** also calls `_load_registry()` with the same `read_text()` semantics. If the worker locale is ASCII for the whole process, failure should occur **before** encode unless (a) the executed tree differed, (b) registry path/content differed between calls, or (c) startup gate was bypassed. Parent Slurm traceback anchors failure at **post-encode** `new_run_record` — treat sequencing as **Medium** confidence; encoding fix applies to **all** `_load_registry` calls regardless.

---

## 5. Root Cause Analysis

### Primary Cause (26277909)

**Implementation defect** in `mirage_ablation/provenance.py`: registry load uses locale-default `read_text()` while `runs/registry.yaml` is UTF-8 with non-ASCII characters in comments. On CSF batch workers with ASCII preferred encoding, load fails.

### Primary Cause (26276516)

**Execution / configuration:** CSF home repo left dirty after operational scp hotfix; **T-036** jobscript used strict `set -e` + `git pull`, aborting before conda/python. Addressed by **`0784c15`** jobscript hardening (not by code path in `targets/`).

### Supporting Evidence

- Registry L1 and byte offset match traceback.
- Local C-locale reproduction matches CSF error class.
- IP-4 execution log documents dirty-tree + `0784c15` remediation for 26276516.

### Confidence Level

| Failure | Confidence |
|---------|------------|
| 26276516 git-pull / dirty tree | **High** |
| 26277909 UTF-8 registry vs ASCII locale `read_text()` | **High** |
| Exact “why after encode not at startup” on same process | **Medium** (see §4 note) |

---

## 6. Issue Classification

| Category | Applicable? | Notes |
|----------|-------------|-------|
| Problem Definition | No | Requirements for run records and registry are clear. |
| Solution Design | No | Dual-track provenance design is sound; encoding is an implementation detail. |
| Implementation Plan | Partial | T-036 names sbatch + acceptance but does not require **C-locale / CSF-locale** smoke for `registry.yaml` reads; optional plan hardening. |
| Execution | **Yes (26276516)** | scp hotfix + pull discipline. |
| Configuration / Environment | **Yes (26277909)** | HPC default locale vs UTF-8 living docs. |

---

## 7. Unrecorded or Unexpected Behaviour

| Finding | Why It Matters |
|---------|----------------|
| Run record written **after** full head encode | GPU-hours lost when bookkeeping fails; consider early run-id / registry probe in plan (follow-up, not root cause). |
| Unit/S3 tests sanitize registry in fixtures | **False confidence** on laptop (UTF-8 default locale + `yaml.dump` without comment lines). |
| Same pattern in `ingest/cli.py` via `verify_manifest_hashes` / `new_run_record` | Other production sbatch stages may hit identical bug on ASCII nodes if not already masked by worker locale. |

---

## 8. Implementation quality gate (IP-4) — timing and coverage

### Run IQG **now**?

**No — defer until after hotfix and T-036 acceptance.**

| Reason | Detail |
|--------|--------|
| Slice incomplete | Execution log: T-034 real-data **OPEN** until T-036 completes; array **26277909** not `COMPLETED 0:0`. |
| Known **4a** FAIL | Mandatory re-verification would fail T-036 acceptance and likely CSF production criteria. |
| IQG input | `implementation-quality-gate` expects slice **COMPLETE** (or explicit checkpoint) before step 5; IP-4 `end_sha` / checkpoint not closed. |

### Run IQG **after hotfix**?

**Yes — after `execute-implementation-plan`:**

1. Fixes registry I/O (e.g. `encoding="utf-8"` on registry reads, or ASCII-only registry comments — prefer explicit UTF-8 in code per [Python pathlib docs](https://docs.python.org/3/library/pathlib.html#pathlib.Path.read_text)).
2. Resubmits T-036; confirms **4× COMPLETED `0:0`** and T-034 real-data checks.
3. Records slice `checkpoint_commit` / `end_sha` for diff `baseline_sha..checkpoint` (`33c02d5` .. post-fix).

### What would have caught the encoding bug?

| Gate | Would catch? |
|------|----------------|
| **T-032** GPU pytest | **No** — no `registry.yaml` read on production path. |
| **Laptop** `pytest tests/unit` (52 passed) | **Unlikely** — macOS UTF-8 locale; fixtures strip non-ASCII comments. |
| **IQG 4a** (if run today) | **Partial** — would **FAIL** on T-036 completion, but might **miss** encoding unless 4a adds **`LANG=C PYTHONUTF8=0`** smoke, e.g. `python -c` registry read or scoped pytest. |
| **IQG 4b** (Bugbot on IP-4 diff) | **Likely** — `read_text()` without encoding on UTF-8 file is a common review finding (Medium–High). |
| **IQG 4c** | **N/A** for this slice. |

**Recommendation:** When IQG runs for IP-4, extend **4a** with an explicit **C-locale registry load** check matching CSF batch conditions, in addition to plan-listed pytest commands.

---

## 9. Recommended Next Step

**Recommended subagent (immediate):** `execute-implementation-plan`

**Action:**

1. Fix `mirage_ablation/provenance.py` (and any parallel `read_text()` on `registry.yaml` in tests if needed) to use **UTF-8** explicitly; add a small unit test that reads the **committed** `runs/registry.yaml` under `LANG=C` / `PYTHONUTF8=0` (or documents `utf-8` parameter only).
2. Confirm **`0784c15`** on CSF home; cancel or let finish failing array **26277909** tasks as appropriate; **resubmit T-036** after fix is pushed and pulled.
3. Verify T-034 acceptance (four heads, `targets_meta.json`, run records on scratch).
4. Append **Ad-hoc changes (pilot)** on IP-4 execution log per investigator handoff; link this report.
5. **Then** invoke `implementation-quality-gate` for IP-4 (`baseline_sha` `33c02d5`, range through fix + T-036 PASS), including C-locale 4a check.

**Optional orchestration:** `business-manager-agent` to sequence fix → resubmit → IQG → PIR.

---

## 10. Alternative Hypotheses

| Hypothesis | Why Not Primary Cause |
|------------|----------------------|
| Embedder / CUDA failure | Parent evidence: models loaded; failure in Python provenance stack after encode. |
| Manifest hash mismatch | Would raise `ManifestHashError` at startup, not `UnicodeDecodeError` in `_load_registry`. |
| `git pull` on 26277909 | Hardening in `0784c15` warn-continues; job reached encode phase. |

---

## 11. Open Questions

- Confirm on CSF worker: `python -c "import locale; print(locale.getpreferredencoding(False))"` in `s3_targets.sbatch` log header (once) for partition **gpuL**.
- Whether partial target HDF5 from failed tasks are valid for `--resume` after fix, or require overwrite audit per head.
- Whether **S1**/**S2** production jobs on **serial** relied on UTF-8 login locale only (same latent bug on ASCII nodes).

---

## 12. Final Assessment

- **Root cause identified:** Yes (two independent failures: git-sync execution; registry encoding implementation × locale).
- **Requires upstream changes:** No (no problem-definition or solution-design change required).
- **Requires re-execution:** Yes — T-036 array after provenance fix; validate run records and T-034 acceptance.

### Notes

- Do not run **implementation-quality-gate** on IP-4 **before** encoding fix and successful T-036 — gate would fail 4a and would not replace the production fix.
- Investigator session did **not** modify code or living docs (report only).