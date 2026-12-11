# Implementation quality gate (re-run): IP-5 S4 splits + IQG 4b remediations

**Date:** 2026-12-11  
**Plan:** [implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-implementation-plan.md](../implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-implementation-plan.md) (Phase 4, T-040–T-044; remediation under ad-hoc IQG slice)  
**Execution log:** [implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-execution-log.md](../implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-execution-log.md) (§ IP-5 + Ad-hoc IQG remediation)  
**Prior gate:** [2026-12-10-ip5-s4-splits-implementation-quality-gate.md](./2026-12-10-ip5-s4-splits-implementation-quality-gate.md) (**FAIL** on `fef1554`)  
**Branch reviewed:** `origin/main` @ **`dff74dd`** (remediation `1dd94ad` + doc follow-ups merged)  
**Diff mode:** range `fef1554..1dd94ad` (4b/4c code + tests); living-docs include registry D2/D6/D8, HG-1 packet README (4a only)  
**Baseline / checkpoint SHAs:** IP-5 production checkpoint `fef1554a8f98c4245a8770556469ea418acadd09` → remediation code **`1dd94ad80e145a5f25175b1ddcffac76c00f4c63`**; doc commits `097b0ac`, `0306c66`, `dff74dd`  
**Production evidence (unchanged):** Slurm **26285151**; HG-1 packet `runs/20261210-s4-production/` (@ production git `fef1554`)  
**Verdict:** **PASS** (4a **PASS**; 4b **PASS** — prior **High ×2 fixed** at `1dd94ad`, no new **High** on remediation slice; 4c **N/A** on remediation diff, prior slice **PASS** unchanged)

*Post-gate (2026-12-11):* Investigator signed **HG-1** and `milestones.M1_data_ready` → **complete** after this re-gate; 4a registry rows in this report snapshot **pre-sign-off** — authoritative gate outcome unchanged (**PASS**).

## 4a Verification

| Check | Command / criterion | Result | Notes |
|-------|---------------------|--------|-------|
| Plan-scoped unit tests (post-remediation) | `python3 -m pytest tests/unit/test_splits.py tests/unit/test_leakage_checklist.py -q` (laptop, `0306c66`) | **PASS** | **18 passed** in 1.83s (+5 tests for L3 / Setting B parity skip) |
| Prior 4b High — Setting B R4 parity | `mirage_ablation/splits/cli.py` `176–186` | **PASS** | `verify_mirage_train_parity()` runs only when `setting == "A"`; B writes `mirage_parity.skipped=True` with documented reason (T-040) |
| Prior 4b High — L3 under `--setting A` | `mirage_ablation/splits/leakage.py` `l3_setting_b_holdout` + unconditional append in `run_checklist` | **PASS** | Holdout validated whenever Setting B `train_indices.parquet` exists and audit `complete`, independent of checklist `--setting` |
| Unit coverage of fixes | `test_run_s4_setting_b_skips_mirage_parity`, `test_l3_*` | **PASS** | Parity mock not called for B; L3 PASS/DEFERRED/FAIL paths exercised |
| CSF unit suite (T-044, production) | `runs/20261210-s4-production/pytest.xml` | **PASS** | **67 passed**, 1 skipped (pre-remediation job **26285151**; not re-run on CSF this gate) |
| CSF Slurm job spot-check | `ssh -o BatchMode=yes csf3 'sacct -j 26285151 …'` | **SKIP** | BatchMode denied (Duo/master not active); sacct evidence unchanged from 2026-12-10 gate |
| HG-1 packet / Setting A artefacts | `runs/20261210-s4-production/` | **PASS** | `split_meta.json`, `leakage_checklist.json` (10 PASS + L3/L7 DEFERRED), `decisions_snapshot.yaml` indexed on branch |
| Registry M1 / HG-1 | `runs/registry.yaml` → `milestones.M1_data_ready`, `human_gates.HG-1_leakage_checklist` | **PASS** | `M1_data_ready.status: pending_hg1` (not `complete`); HG-1 `pending`; `IP-5_S4_splits` notes explicitly defer M1 until investigator sign-off (T-051) |
| Registry decisions | D2, D6, D8 recorded `2026-12-11` | **PASS** | Aligns with execution log; does not claim HG-1 signed |

## 4b Bugbot

**Mode:** in-place adversarial review per `review-bugbot` skill (no `bugbot` Task tool in this run).  
**Scope:** `git diff fef1554..1dd94ad` — `mirage_ablation/splits/cli.py`, `mirage_ablation/splits/leakage.py`, `tests/unit/test_splits.py`, `tests/unit/test_leakage_checklist.py`.

| Severity | Location | Finding | Status (open/fixed/waived) |
|----------|----------|---------|----------------------------|
| High | `cli.py:176-179` (prior) | Setting B incorrectly required MIRAGE R4 parity | **fixed** (`1dd94ad`) |
| High | `leakage.py:170-216` (prior) | L3 skipped when checklist ran with `--setting A` despite B artefacts | **fixed** (`1dd94ad` — `l3_setting_b_holdout`) |
| Medium | `leakage.py:296-305` | L6 always PASS if `pca_hits` non-empty (T-043) | **open** (unchanged in remediation; production `pca_artifact_count=0`) |
| Medium | `leakage.py:232-237` | L4 subset vs equality on tune/test subject sets | **open** (unchanged) |
| Medium | `leakage.py:98-132`, L8 sample | L1/L8 coverage gaps | **open** (unchanged) |
| Low | `build_indices.py:318-320` | `split_meta.no_target` hardcoded 0 | **open** (unchanged) |
| — | Remediation diff | New logic regressions | **PASS** — no additional **High** |

**4b gate:** **PASS** (mandatory **High** remediations verified in code and tests).

## 4c Security review

**Applicable on full IP-5 slice:** `scripts/preflight.py`, `scripts/csf/s4_splits.sbatch` (2026-12-10 review).  
**Remediation diff:** `cli.py` / `leakage.py` only — file-path and parquet I/O; no auth, secrets, or shell interpolation changes.

| Severity | Location | Finding | Status |
|----------|----------|---------|--------|
| — | `fef1554..1dd94ad` | No new sensitive surfaces | **N/A** for re-diff |
| — | Carried from 2026-12-10 | Integrity hardening (L6, manifest optional, L8 walk, `git pull` in sbatch) | **open** (non-blocking; aligned with 4b Medium) |

**4c gate:** **PASS** (no new Critical/High security regressions in remediation).

## Blockers before PIR (step 5)

- None for IP-5 code slice + IQG remediation at `1dd94ad`.
- **HG-1 investigator sign-off** remains **outstanding** (`human_gates.HG-1_leakage_checklist: pending`); this gate does **not** sign HG-1 and does **not** mark `M1_data_ready` complete.
- **Recommended follow-ups** (non-blocking): L6 fail on `pca_hits`; L4 equality; full L8 manifest walk; `s4_splits.sbatch` manifest backup pattern (per prior gate).

## Recommendation

**Proceed to post-implementation-review** for IP-5 S4 (T-040–T-044) including remediation checkpoint `1dd94ad`, with explicit scope that HG-1 human gate and M1 milestone completion remain investigator actions after packet review.