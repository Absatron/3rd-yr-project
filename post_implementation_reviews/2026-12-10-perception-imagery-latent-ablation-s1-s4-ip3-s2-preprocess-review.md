# Post-Implementation Review: IP-3 Phase 2 S2 Preprocess (T-020–T-024)

**Date:** 2026-12-10  
**Reviewer:** AI-assisted (post-implementation-review subagent)  
**Scope:** **IP-3 Phase 2 only** — tasks T-020, T-021, T-022, T-023, T-024 (excludes S1, T-031, later phases)  
**Problem definition equivalent:** Track B ingest scope in `docs/workflow_stages/pipeline_definitions/` (referenced by plan); leakage and MIRAGE numerics per plan §3 (R2, R3) and HC-04  
**Solution design:** [docs/workflow_stages/model_designs/2026-09-06-perception-imagery-latent-ablation-option-3.md](../docs/workflow_stages/model_designs/2026-09-06-perception-imagery-latent-ablation-option-3.md) (Track B package; shared S1–S4 with Track A consumption of processed betas)  
**Implementation plan:** [implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-implementation-plan.md](../implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-implementation-plan.md) § Phase 2, §5 S2 data contract, milestone IP-3  
**Execution report:** [implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-execution-log.md](../implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-execution-log.md) § Slice boundary — IP-3 Phase 2; § IQG remediation  
**Quality gate:** [docs/quality_gates/2026-12-10-ip3-s2-preprocess-implementation-quality-gate.md](../docs/quality_gates/2026-12-10-ip3-s2-preprocess-implementation-quality-gate.md) (**PASS** after remediation)  
**Git reviewed:** checkpoint **`2bc1ad6`** (IP-3 slice) + remediation **`b9e2c7c`** on `origin/main`; baseline **`e4a3648`**

---

## 1. Review Scope & Method

- **Implementation version:** Commits `e4a3648..2bc1ad6` (S2 feature slice) and `b9e2c7c` (IQG remediation: `s2_run.py`, unit test, CSF doc note, quality gate report).
- **Artifacts examined:** `mirage_ablation/ingest/preprocess.py`, `s2_run.py`, `cli.py` (S2 path), `scripts/csf/s2_preprocess.sbatch`, `tests/unit/test_preprocess.py`, `tests/unit/test_preprocessing_no_imagery_leak.py`, `tests/unit/test_ingest_cli_s2.py`, `runs/registry.yaml` (`s2_preprocess_*`, `pipeline_order.IP-3_S2_preprocess`, `package_status`), `runs/execution_log.md`, `AGENTS.md`, `docs/CSF/csf-environment.md` (§ Home clone vs scratch), quality gate report; git history for `2bc1ad6` / `b9e2c7c`.
- **Out of scope:** S1 production artifacts, T-031-M1 HF sync, CSF scratch file inspection (claims taken from execution log + registry; no SSH artifact audit in this review).
- **Comparison approach:** Plan acceptance criteria vs execution log vs on-disk code/tests; classify deviations as recorded vs unrecorded; cross-check IQG findings against `HEAD` code.

---

## 2. Summary of Findings

| Category | Count |
|---|---|
| Recorded deviations (execution log Deviations Register + T-024 PARTIAL + Setting B deferral + IQG section) | 5 operative |
| Unrecorded deviations (found in this review) | 6 |
| Emergent developments | 5 |
| Documentation gaps | 7 |

---

## 3. Plan vs Execution Report

| Planned item | Execution outcome | Recorded in log? | Notes |
|---|---|---|---|
| **T-020** Perception norm (setting-specific, train-only) | **As planned / PASS** (Setting A) | Yes | `preprocess.py`: chunked float64 fit, `ddof=1`, zero-std handling, `betas` float32 contract. Setting B **not run** on live audit (`SettingBUnavailable`). |
| **T-021** Imagery per-run z-score + mean16 | **As planned / PASS** | Yes | Block z-score with `STD_EPS=1e-6`; `mean_imagery_reps` requires 16 reps; CSF claims `(18, V_s)` all `n_reps==16`. |
| **T-022** Leakage unit test (6 named tests) | **As planned / PASS** | Yes | Six `test_*` functions match plan IDs 1–6; laptop **6/6**; log cites CSF **12 passed** (leak + preprocess bundle). |
| **T-023** S2 CLI + e2e | **As planned / PASS** | Yes | `--stage S2`, `--norm-setting`, manifest gate, `s2_report.json`, run records via `test_ingest_cli_s2.py`. |
| **T-024** `s2_preprocess.sbatch` + 8× Slurm **COMPLETED 0:0** | **Different / PARTIAL** | Yes | Array **26271590** all **FAILED**; **8/8** `s2_report.json` `pass: true` via **manual serial CLI** on login node; **scp** deploy. Plan Slurm checkbox **not** met. |
| **Setting B** production (`perception_z_setting_b`) | **Not done (deferred)** | Yes | Blocked on B11 / `clip_audit_status=pending_weights` — consistent with plan C4/D2 and T-020 acceptance on synthetic complete audit only. |
| **IQG remediation** (`s2_outputs_exist`, row guards) | **Different / PASS** | Partially | Log § IQG remediation + `runs/execution_log.md`; slice `end_sha` still **`2bc1ad6`** only. |

**Execution log internal inconsistency:** § IP-3 Summary still recommends “slice checkpoint commit” and § T-024 notes “no origin commit yet,” while git shows **`2bc1ad6`** on `origin/main` and follow-on **`b9e2c7c`**. `runs/execution_log.md` line on “checkpoint not created” is **stale** relative to pushed commits.

---

## 4. Execution Report vs Actual Implementation

| Area | Expected (per plan/report) | Actual implementation | Recorded? |
|---|---|---|---|
| `preprocess.py` | No `torch` in S1/S2/S4 modules | No `torch` import in `preprocess.py` | Yes (plan convention) |
| `fit_perception_norm` rejects imagery | TypeError or ValueError | `ValueError` via `n_sessions` attr, row count `IMAGERY_TRIAL_COUNT`, index bounds | Yes (equivalent) |
| S2 output paths | §5 `betas_masked/subjNN/` files | `resolve_s2_paths` matches plan filenames; imagery artifacts shared across norm settings | Yes |
| `s2_outputs_exist` | Implicit idempotent skip | **`2bc1ad6`:** `perception_z **or** imagery_z` → blocked partial Setting B / resume; **`b9e2c7c`:** all **four** files required | Yes (IQG); pre-fix code on CSF at production time |
| Trial table vs HDF5 rows | Plan implies aligned tables | **`b9e2c7c`:** `ValueError` if parquet row count ≠ H5 rows (perception + imagery) | Yes (IQG) |
| `s2_preprocess.sbatch` | T-014 pattern; serial array 1-8%4 | Present; `git pull --ff-only` warn-continue; **`--overwrite`** on CLI | Partially (`--overwrite` not in plan text; IQG row 34 says “No `--overwrite`” — **contradicts** code at `2bc1ad6`/`HEAD`) |
| Manifest hash gate before S2 | T-003 on all CLIs | `_run_s2` runs after `verify_manifest_hashes()` in `main` | Yes |
| Production provenance | `git_commit` on H5 attrs | Manual/scp run likely stamped **short hash of CSF tree at `2bc1ad6`**, not **`b9e2c7c`** | No |
| Registry `IP-3` status | Milestone complete | `pipeline_order.IP-3_S2_preprocess.status: complete`; `package_status: ip3_s2_t024_production_pass` | Yes |
| CSF pytest leak on CSF | T-022 laptop **and** CSF | Claimed **6/6** on CSF in log; not re-run in this review | Yes (claim only) |
| Track B venv pytest | Full parity | IQG: `.venv-track-b` **pyarrow** break; system `python3` **15/16** S2 tests pass | Yes (IQG) |

---

## 5. Unrecorded Deviations (Critical)

| Deviation | Impact | Why it matters | Recommended action |
|---|---|---|---|
| Slice boundary **`end_sha`** frozen at **`2bc1ad6`** while authoritative code includes **`b9e2c7c`** | Medium | PIR scope, provenance, and `git_commit` attrs on scratch do not align with “complete IP-3” on `origin/main`; agents may diff wrong range. | Update implementation execution log slice table: `end_sha` / `checkpoint_commit` → `b9e2c7c`; note IQG as post-checkpoint amendment, not separate milestone. |
| CSF **8/8 S2 outputs** produced with **`2bc1ad6`** `s2_outputs_exist` OR-logic | Low–medium | Data likely correct (manual run used **`--overwrite`**, full pipeline); operational resume/idempotency was wrong until `b9e2c7c`. No log entry that scratch artifacts were **not** re-run after IQG fix. | Record in execution log: production git short SHA per subject from `s2_report` / H5 attrs; state whether re-run after `b9e2c7c` is required (recommend spot-check attrs only if full re-run costly). |
| `runs/execution_log.md` “slice checkpoint **not** created” | Low | Contradicts `2bc1ad6` on origin and later CSF home reset to `5c96847`/`origin/main`. | Amend dated paragraph to reflect pushed commits and home reconcile. |
| IQG report §4b: sbatch “**No** `--overwrite`” | Low | File **includes** `--overwrite`** at line 42 (`2bc1ad6` onward); finding is factually wrong in gate doc. | Reconcile quality gate table row 34 to “has `--overwrite`” and cross-reference open Bugbot idempotency note. |
| Implementation log § IP-3 Summary still says “recommend **implementation-quality-gate**” | Low | Gate **PASS** exists; text predates gate completion. | Mark recommendation superseded; link gate report. |
| **Login-node** manual S2 (AGENTS.md: no compute on login nodes) | Medium (process) | 8-subject serial CLI on CSF login for production acceptance; plan T-024 intended **sbatch**. | Log as operational deviation in deviations register; prefer green `s2_preprocess.sbatch` resubmit for provenance. |

---

## 6. Emergent Developments

| Development | Trigger | Current State | Should be documented as |
|---|---|---|---|
| **scp + divergent CSF home** deploy pattern | Laptop commits pending; array **26271590** `git pull` fail | Documented in `docs/CSF/csf-environment.md` § Home clone vs scratch; registry notes for S2 + T-031-M1 | **Accepted operational procedure** (with mandatory `git reset --hard origin/main` after push) |
| **`git pull --ff-only` warn-continue** in sbatch | Avoid hard-fail on dirty home | In `s2_preprocess.sbatch` | **Accepted** with caveat: can run stale tree if pull fails |
| **IQG `s2_outputs_exist` OR bug** | Setting B / partial resume | **Fixed** in `b9e2c7c` | **Accepted fix**; classify pre-fix as shipped defect in slice postmortem |
| **Non-atomic S2** (perception then imagery) | Mid-pipeline failure | IQG **open** low: partial `betas_masked/` tree | **Follow-up work** (transactional wrapper or documented recovery) |
| **`--all-subjects` + Setting B** aborts entire loop | First subject `SettingBUnavailable` | CLI returns 1 immediately (tested) | **Accepted behaviour** under current audit; document for operators |

---

## 7. Validation Enablement Review

**N/A** — scientific ingest milestone; no product validation strategy in scope.

---

## 8. Documentation Reconciliation Actions

| Document | Change needed | Reason |
|---|---|---|
| `implementation_plans/…-s1-s4-ingest-execution-log.md` | Update § Slice boundary IP-3: `end_sha` / `checkpoint_commit` → **`b9e2c7c`**; extend `files_touched` with IQG files; refresh § Summary (checkpoint + IQG complete). | Slice boundary understates shipped code. |
| `implementation_plans/…-execution-log.md` | Set T-024 status narrative: Slurm checkbox **open** until green array; optional resubmit command with S1 job id dependency. | Plan acceptance vs registry still PARTIAL on Slurm. |
| `runs/execution_log.md` | Fix 2026-12-10 IP-3 paragraph: remove “checkpoint not created”; add `2bc1ad6` / `b9e2c7c` SHAs; note login-node manual path vs AGENTS policy. | Stale claim vs git reality. |
| `runs/registry.yaml` | Add `ip3_git_commits: [2bc1ad6, b9e2c7c]` (or `ip3_end_sha: b9e2c7c`); optional `s2_preprocess_production_manual.git_commit` per subject if captured. | Single source of truth for milestone provenance. |
| `docs/quality_gates/2026-12-10-ip3-s2-preprocess-implementation-quality-gate.md` | Correct §4b sbatch `--overwrite` row; note gate diff range should include `b9e2c7c` for operational truth. | Factual mismatch with `s2_preprocess.sbatch`. |
| `docs/CSF/csf-environment.md` | Add **S2 production** subsection: `s2_preprocess.sbatch`, env vars `BETA_VERSION`, `NORM_SETTING`, dependency on S1 array id, expected outputs path. | Plan §6 references sbatch; living CSF doc only mentions S2 failure mode in home-clone section. |
| `docs/workflow_stages/execution_plans/*-execution-log.md` | Milestone line: IP-3 S2 complete (Setting A 8/8); T-024 Slurm partial; Setting B deferred B11. | AGENTS.md living doc rule when milestone changes. |

---

## 9. Risks Introduced by Deviations

| Risk | Source | Likelihood | Impact | Mitigation |
|---|---|---|---|---|
| Future S2 reruns hit **stale CSF home** tree | scp + warn-continue pull | Medium | Wrong code on array | Enforce home reset procedure before sbatch; resubmit **26271590** successor after `b9e2c7c` |
| **Partial S2 outputs** after crash | Non-atomic perception→imagery writes | Low | Downstream S4/splits read inconsistent mask tree | Use `--overwrite` or document manual cleanup; follow-up atomic stage |
| **Setting B** norms never run until B11 | Deferred by audit | High (expected) | Track B Setting B blocked | No S5 Setting B until audit complete + S2 B array |
| **Provenance drift** scratch attrs vs `origin/main` | Manual CLI at `2bc1ad6` | Medium | HG-1 / reproducibility audits | Record attr `git_commit` in registry; optional light re-run one subject on `b9e2c7c` |
| **`.venv-track-b` pytest** false negatives | pyarrow 17 `pyarrow.fs` | Medium | CI/agent thinks S2 broken | Repair env or document `python3` as gate interpreter for ingest tests |

---

## 10. Suitability for Future Changes

- **Is the current documentation sufficient for safe modification?** **Mostly no** — code and tests on `origin/main` (`b9e2c7c`) are fit for IP-4 prep, but slice boundary SHA, execution_log stale lines, and T-024 Slurm acceptance leave operational ambiguity.
- **Missing:** authoritative end commit for IP-3; whether scratch S2 outputs are tied to `2bc1ad6` or `b9e2c7c`; green Slurm verification for T-024.
- **New design/plan required?** **No** — deviations are operational and one post-checkpoint bugfix within the same task scope.

---

## 11. Final Assessment

| Criterion | Verdict |
|---|---|
| Implementation matches documented reality (code/tests on `b9e2c7c`) | **Yes** for T-020–T-023; **Yes** for T-024 outputs (Setting A 8/8); **Partial** for T-024 Slurm acceptance |
| All deviations now recorded | **No** — six unrecorded items in §5 |
| Documentation fit for future work | **No** until reconciliation actions applied |
| IQG (4a–4c) | **PASS** (code); T-024 operational **PARTIAL** per gate and log |

### Overall verdict

**Acceptable with reconciliation** — Setting A S2 science implementation aligns with plan §5, R3, and HC-04 (corroborated by **16/16** S2 unit tests and leak suite on system Python). Milestone may stand for **IP-4 entry** that does not require Setting B norms. Reconcile living docs and optionally close T-024 Slurm checkbox before treating production path as fully plan-compliant.

### Required follow-up actions

1. Route **`documentation-reconciliation`** with this review path; apply §8 table.
2. Investigator/`execute-implementation-plan`: optional **resubmit** `scripts/csf/s2_preprocess.sbatch` on CSF after clean home clone; log **COMPLETED 0:0** ×8 to clear T-024 plan checkbox.
3. On **B11** completion: run S2 **Setting B** for all subjects (not in T-020–T-024 closure for Setting A only).

---

## Appendix — Task acceptance spot-check (artifact-level)

| Criterion (plan) | Evidence |
|---|---|
| T-020 NumPy ref `atol=1e-6` | `test_fit_perception_norm_matches_numpy_reference` |
| T-020 `betas` float32, row order | `test_apply_norm_betas_dataset_contract` |
| T-020 Setting B raises on live audit | `test_select_norm_setting_b_raises_on_pending_audit` |
| T-021 block z-score | `test_zscore_imagery_blocks_zero_mean_unit_std` |
| T-021 15 reps raises | `test_mean_imagery_reps_raises_on_fifteen_reps` |
| T-022 six leak tests | Named functions in `test_preprocessing_no_imagery_leak.py` |
| T-023 Setting B CLI | `test_ingest_cli_s2.py` |
| T-024 sbatch file | `scripts/csf/s2_preprocess.sbatch` at `2bc1ad6` |
| IQG fix | `test_s2_outputs_exist_requires_full_pass_not_imagery_only` in `b9e2c7c` |