# Implementation quality gate: IP-5 S4 splits + leakage checklist (T-040–T-044)

**Date:** 2026-12-10  
**Plan:** [implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-implementation-plan.md](../implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-implementation-plan.md) (Phase 4, T-040–T-044)  
**Execution log:** [implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-execution-log.md](../implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-execution-log.md) (§ Slice boundary — IP-5)  
**Diff mode:** range `d30adb2..fef1554` (4b/4c via natural-language scope on slice files)  
**Baseline / checkpoint SHAs:** `d30adb2b043f9f1ee4d9d5b3a00360742c4bdd32` → `fef1554a8f98c4245a8770556469ea418acadd09` (`fix(s4): L9 caption manifest match exact npy path only`); docs/HG-1 packet follow-up **`7843b4b`** on `main` (outside code checkpoint)  
**Verdict:** **FAIL** at checkpoint `fef1554` (4a **PASS**; 4b **FAIL** — two open **High** on Setting B / L3; 4c **PASS**). **Superseded for IP-5 overall:** [2026-12-11 re-run](./2026-12-11-ip5-s4-splits-implementation-quality-gate-rerun.md) **PASS** after remediation **`1dd94ad`** on `origin/main`.

## 4a Verification

| Check | Command / criterion | Result | Notes |
|-------|---------------------|--------|-------|
| Plan-scoped unit tests | `python3 -m pytest tests/unit/test_splits.py tests/unit/test_leakage_checklist.py -q` (laptop, HEAD `7843b4b`) | **PASS** | **13 passed** in 1.12s (matches T-042 **13/13**) |
| CSF unit suite (T-044) | `runs/20261210-s4-production/pytest.xml` | **PASS** | **67 passed**, 1 skipped, 0 failures (`test_splits` ×8, `test_leakage_checklist` ×5) |
| CSF Slurm job | `ssh -o BatchMode=yes csf3 'sacct -j 26285151 …'` | **PASS** | **26285151** `COMPLETED` `0:0`, elapsed **00:04:33** (matches execution log) |
| Setting A `split_meta.json` | HG-1 packet | **PASS** | `train_rows=191882`; `test_index_rows` / `tune_imagery_rows` = **72**; `mirage_parity.all_subjects_match=true`; `beta_version=betas_fithrf_GLMdenoise_RR`; `no_target` via `exclusion_counts.no_target=0` |
| Leakage checklist (T-043 real data) | `runs/20261210-s4-production/leakage_checklist.json` | **PASS** | **10 PASS**, **2 DEFERRED** (L3 `setting_b_unavailable:B11`, L7 `s0_3_pending`), **0 FAIL**, `exit_code=0` |
| L9 caption parity | checklist evidence | **PASS** | `text_head_caption_sha256` == `manifest_caption_sha256` (`6488890e…`) |
| Registry milestone | `runs/registry.yaml` → `IP-5_S4_splits` | **PASS** | `status: complete`, `baseline_sha: d30adb2`, `checkpoint_commit: fef1554`, job **26285151**, notes align with execution log |
| Slice commit hygiene | `git log --oneline d30adb2..fef1554` | **PASS** | **7 commits**, all IP-5 S4 (+ leakage remediations); parent of `28e9ddf` = `d30adb2` |

**Commits in range `d30adb2..fef1554` (code):** `28e9ddf` (slice), `abf5c9c` … `fef1554` (leakage/L9 fixes). **9 files**, +1684 LOC (splits package, preflight, sbatch, tests).

## 4b Bugbot

**Mode:** natural language, subagent `composer-2.5` ([Bugbot](0054d2d8-2d91-447a-836b-15c1394741bb)).

| Severity | Location | Finding | Status (open/fixed/waived) |
|----------|----------|---------|----------------------------|
| High | `mirage_ablation/splits/cli.py:176-179` | `verify_mirage_train_parity()` runs for **Setting B** after `build_setting_b`, comparing train rows to full MIRAGE `load_nsd` mask; intentional B exclusions will fail parity and exit **1** once B11 completes (sbatch treats non-2 as fatal). T-040 limits R4 parity to **Setting A**. | **open** |
| High | `mirage_ablation/splits/leakage.py:170-216` | L3 overlap validation runs only when `setting == "B"`. Production `s4_splits.sbatch` runs `--leakage-checklist --setting A`. If Setting B splits exist with `clip_audit_status == "complete"`, L3 still emits **DEFERRED** instead of verifying `train_B ∩ audit exclusions = ∅`. | **open** |
| Medium | `mirage_ablation/splits/leakage.py:296-305` | L6 always **PASS** even if `pca_hits` non-empty (plan T-043: fail if PCA artefacts under `processed/`). Production `pca_artifact_count=0`. | **open** |
| Medium | `mirage_ablation/splits/leakage.py:232-237` | L4 uses subset checks (`<=`) on test/tune imagery subject sets vs plan equality. Production sets match plan. | **open** |
| Medium | `mirage_ablation/splits/leakage.py:98-132`, `354-365` | L1 omits `fit_trial_index_sha256` cross-check; L8 samples first 5 manifest artifacts only. | **open** |
| Low | `mirage_ablation/splits/build_indices.py:318-320` | `split_meta.no_target` hardcoded **0** (misleading meta; failures use `MissingTargetRowError`). | **open** |
| — | `build_indices.py`, `test_splits.py` | Setting A roles, shared1000 exclusion, Setting B subset/audit, MIRAGE parity fixture, deterministic parquet | **PASS** |
| — | `checklist_exit_code()` / preflight | Allow-list L3/L7 DEFERRED matches D5; production exit 0 | **PASS** |

**4b gate:** **FAIL** — two **High** findings remain open (policy: fix or investigator **WAIVED** before overall PASS).

## 4c Security review

**Applicable** (`scripts/preflight.py`, `scripts/csf/s4_splits.sbatch`, manifest/leakage paths); subagent `composer-2.5` ([Security Review](fae0353d-d76b-4a26-88c3-f4c386ccf759)).

| Severity | Location | Finding | Status (open/fixed/waived) |
|----------|----------|---------|----------------------------|
| High | `mirage_ablation/splits/leakage.py:296-306` | L6 hardcoded PASS (same as 4b Medium/integrity) | **open** (overlaps 4b) |
| High | `mirage_ablation/splits/cli.py:136-150` | `verify_manifest_hashes()` vs optional `--manifest` not bound; **not used** in `s4_splits.sbatch` | **open** (dev/operator footgun) |
| Medium | `leakage.py:355-365`, `356-360` | Partial L8 hash walk; `relative_path` without `resolve()` containment | **open** |
| Medium | `scripts/csf/s4_splits.sbatch:27` | Bare `git pull` without manifest backup/restore (weaker than `s3_targets.sbatch`) | **open** |
| — | Scoped slice | No secrets, pickle, or shell injection in reviewed files; default CSF path uses fixed env | **PASS** |

**4c gate:** **PASS** (no Critical remote-exploitation blockers; open items are integrity hardening aligned with 4b).

## Blockers before PIR (step 5)

1. **4b High — Setting B parity gate** (`cli.py`): skip or replace parity check for Setting B before B11 production; otherwise Setting B CLI cannot succeed post-audit.
2. **4b High — L3 under `--setting A`** (`leakage.py`): when `train_indices.parquet` exists under `setting_b` and audit is complete, validate B holdout regardless of checklist `--setting` (or require explicit `--setting B` run in sbatch after B build).

**Not blockers for Setting A HG-1 packet (current boundary):** T-044 delivered Setting A splits, checklist **10 PASS + L3/L7 DEFERRED**, CSF **26285151** green; investigator HG-1 sign-off still required per plan (do not start S5+ / Track B training until HG-1).

**Recommended before B11 / Setting B production (may be fixed in a small follow-up slice):**

- L6 fail when `pca_hits` non-empty; tighten L4 equality; full L8 manifest walk; `s4_splits.sbatch` manifest backup pattern from IP-4 reconciliation.

## Recommendation

**Do not proceed to post-implementation-review** for the full IP-5 code slice until **4b High** items are **fixed** (route **`execute-implementation-plan`**) **or** the investigator records explicit **WAIVED** acceptance tied to D5/D8 (Setting B deferred) in the execution log.

**4a evidence** supports delivering the **HG-1 review packet** at `runs/20261210-s4-production/` for investigator sign-off on **Setting A** at the S4 boundary.

Re-run **implementation-quality-gate** after parity/L3 patches (target checkpoint after fixes).

## Remediation follow-up (2026-12-11)

**4b High remediations** (Setting B MIRAGE parity skip in `cli.py`; L3 holdout when Setting B splits on disk under `leakage.py`) are committed on **`origin/main`** @ **`1dd94ad`** with unit test updates (`test_splits.py`, `test_leakage_checklist.py`). Laptop verification: **18 passed** (`python3 -m pytest tests/unit/test_splits.py tests/unit/test_leakage_checklist.py -q`).

**Commit SHA:** `1dd94ad` (`runs/registry.yaml` → `study.ip5_iqg.remediation_checkpoint`)

**4a verdict unchanged.** Overall IQG **FAIL** until re-gate confirms 4b High items **fixed** (or investigator WAIVED). Orchestrator should re-run **implementation-quality-gate** on the remediation checkpoint. HG-1 investigator sign-off remains **pending**; `M1_data_ready` **not** complete per T-051.

**Re-run (2026-12-11):** [2026-12-11-ip5-s4-splits-implementation-quality-gate-rerun.md](./2026-12-11-ip5-s4-splits-implementation-quality-gate-rerun.md) — **PASS** on remediation `1dd94ad` (4b High ×2 **fixed**).