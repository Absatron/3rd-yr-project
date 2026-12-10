# Implementation quality gate: IP-3 Phase 2 S2 preprocess (T-020–T-024)

**Date:** 2026-12-10  
**Plan:** [implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-implementation-plan.md](../implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-implementation-plan.md) (T-020–T-024)  
**Execution log:** [implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-execution-log.md](../implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-execution-log.md) (§Slice boundary — IP-3 Phase 2)  
**Diff mode:** initial gate `e4a3648..2bc1ad6`; remediation re-run `2bc1ad6..b9e2c7c` (IQG fix commit `b9e2c7c` + intermediate doc/HF commits — see addendum)  
**Baseline / checkpoint SHAs:** slice `e4a3648` → `2bc1ad6`; remediation tip `b9e2c7cdf0c0cf1d357fc093ea974bc8b3a705a3`  
**Verdict:** **PASS** (4a–4c re-run after `b9e2c7c` confirmed; T-024 Slurm checkbox still **PARTIAL** per execution log — operational, not code blocker)

## 4a Verification

| Check | Command / criterion | Result | Notes |
|-------|---------------------|--------|-------|
| T-020/T-021 `test_preprocess.py` | `python3 -m pytest tests/unit/test_preprocess.py -q` | **PASS** (subset of 15) | NumPy ref, `betas` HDF5 contract, block z-score, rep-count errors |
| T-022 leakage suite | `python3 -m pytest tests/unit/test_preprocessing_no_imagery_leak.py -q` | **PASS** (6/6) | Matches executor claim (laptop) |
| T-023 S2 CLI e2e | `python3 -m pytest tests/unit/test_ingest_cli_s2.py -q` | **PASS** (3/3) | Setting A e2e; Setting B exit + stderr |
| Combined S2 unit slice | `python3 -m pytest tests/unit/test_preprocess.py tests/unit/test_preprocessing_no_imagery_leak.py tests/unit/test_ingest_cli_s2.py -q` | **PASS** (15/15) | Re-run 2026-12-10 gate |
| Full laptop `tests/unit` | `python3 -m pytest tests/unit -q` | **PASS** (40 passed, 1 skipped) | No regressions outside S2 slice |
| Track B venv parity | `.venv-track-b/bin/python -m pytest` (same three files) | **FAIL** | `pyarrow` 17.0.0 broken (`No module named 'pyarrow.fs'`) → 3 S2 CLI tests error; **code passes under system `python3`** — env drift, not slice regression |
| T-024 plan acceptance (Slurm 8× `COMPLETED 0:0`) | Not re-run on CSF this gate | **PARTIAL** (per execution log) | Array **26271590** all FAILED; 8/8 `s2_report.json` via manual CLI + scp deploy — matches log **PARTIAL**, not plan checkbox |
| T-024 `s2_preprocess.sbatch` present | `scripts/csf/s2_preprocess.sbatch` in range `2bc1ad6` | **PASS** | File added; green array not verified |

## 4b Bugbot

**Mode:** `natural language` scoped to `e4a3648..2bc1ad6` (subagent `composer-2.5`).

| Severity | Location | Finding | Status (open/fixed/waived) |
|----------|----------|---------|----------------------------|
| **High** | `mirage_ablation/ingest/s2_run.py:54-55` | `s2_outputs_exist` OR logic blocked Setting B / partial resume. | **fixed** — requires norm pair **and** imagery pair (all four artifacts) |
| Medium | `mirage_ablation/ingest/s2_run.py:54-55` | Partial-failure resume blocked by OR logic. | **fixed** (same change) |
| Medium | `mirage_ablation/ingest/s2_run.py:94-100` | Trial row count vs HDF5. | **fixed** — `ValueError` if parquet rows ≠ H5 rows (perception + imagery) |
| Low | `mirage_ablation/ingest/s2_run.py:105-130` | Stage not atomic across perception + imagery artifacts; mid-pipeline failure leaves inconsistent `betas_masked/` tree. | **open** |
| Low | `mirage_ablation/ingest/cli.py:207-209` | `--all-subjects` + Setting B aborts entire loop on first `SettingBUnavailable`. | **open** |
| Low | `scripts/csf/s2_preprocess.sbatch` | Slurm retries after partial failure vs existence check (sbatch passes `--overwrite` since `2bc1ad6`). | **open** (idempotency semantics improved in `b9e2c7c`) |

**MIRAGE / HC-04 (no bugs filed):** Train-only Setting A fit, imagery excluded from perception stats, per-run imagery z-score, `betas` float32 drop-in contract — corroborated by unit + leak tests.

## 4c Security review

**Applicable** (ingest CLI paths + CSF sbatch); subagent `composer-2.5`, same slice scope.

| Severity | Location | Finding | Status (open/fixed/waived) |
|----------|----------|---------|----------------------------|
| — | — | No critical/high issues for offline CSF single-user threat model; no secrets in slice files; HDF5 tmp + `os.replace`; quoted sbatch. | **PASS** |
| Low | `mirage_ablation/ingest/cli.py:172-175` | `--manifest` not confined under `manifests_dir()` (`..` / arbitrary read). | **open** (defense in depth) |
| Low | `mirage_ablation/ingest/cli.py:186-187` | `--subject` not validated against `SESSIONS` 1–8 for S2. | **open** (defense in depth) |
| Informational | `cli.py` / `s2_run.py` / provenance logging | Full scratch paths in Slurm logs and run metadata — expected for HPC. | **open** (informational) |

## Remediation (2026-12-10, post–[IQG IP-3 S2 slice](3650839b-2677-4b3b-9be9-dcf21e79c9dd))

- `s2_outputs_exist`: all four artifacts required (setting-specific norm pair + shared imagery pair).
- Trial/HDF5 row guards in `run_s2_subject`.
- `test_s2_outputs_exist_requires_full_pass_not_imagery_only` + **16/16** S2 unit tests green (`python3 -m pytest`).

## Remaining (non-blocking for PIR)

1. **T-024 Slurm:** optional resubmit `s2_preprocess.sbatch` after push (8/8 artefacts already PASS via manual CLI).
2. **Optional:** Repair `.venv-track-b` pyarrow (`pyarrow.fs`).

## Addendum: IQG re-run after fix commit `b9e2c7c` (2026-12-10)

Parent pushed remediation to `origin`; gate agent re-ran **4a–4c** on range `2bc1ad6..b9e2c7c` with **primary code scope** = commit `b9e2c7c` (`mirage_ablation/ingest/s2_run.py`, `tests/unit/test_preprocess.py`). Intermediate commits in range (`8ddc4b5`, `c2722a8`, `5c96847`) are registry/docs/HF-download only — no S2 logic regressions flagged.

### 4a Verification (re-run)

| Check | Command / criterion | Result | Notes |
|-------|---------------------|--------|-------|
| S2 unit slice (plan IP-3) | `python3 -m pytest tests/unit/test_preprocess.py tests/unit/test_preprocessing_no_imagery_leak.py tests/unit/test_ingest_cli_s2.py -q` | **PASS** (16/16) | Includes `test_s2_outputs_exist_requires_full_pass_not_imagery_only`; exit 0, 1.69s |
| T-024 Slurm acceptance | Not re-run on CSF | **PARTIAL** (unchanged) | Per execution log |

### 4b Bugbot (re-run)

**Mode:** `natural language` scoped to `2bc1ad6..b9e2c7c`, focus `b9e2c7c` (subagent `composer-2.5`, [review](136d8175-0a9b-4276-b389-ab94144ba576)).

| Severity | Location | Finding | Status (open/fixed/waived) |
|----------|----------|---------|----------------------------|
| **High** | `mirage_ablation/ingest/s2_run.py:54-58` | Prior single-file OR on `perception_z` / `imagery_z` blocked Setting B and partial resume. | **fixed** in `b9e2c7c` |
| Low | `mirage_ablation/ingest/s2_run.py:87-88` | Four files present ⇒ skip even if `s2_report.json` has `pass: false`; retry needs `--overwrite`. | **open** |
| Low | `mirage_ablation/ingest/s2_run.py:97-112` | Row guards match **counts** only, not `beta_index` ↔ H5 alignment. | **open** |
| Low | `mirage_ablation/ingest/s2_run.py:122-147` | Non-atomic stage; resume re-runs from `fit_perception_norm`, not per-artifact skip. | **open** |
| Low | `mirage_ablation/ingest/s2_run.py:54-58` | Zero-byte files satisfy `is_file()` existence gate. | **open** |
| Info | Tests | No unit test for parquet/HDF5 row `ValueError` or Setting B after A without `--overwrite`. | **open** (coverage) |

**No new high/medium bugs** in remediation; HC-04 / Setting A vs B norm logic unchanged.

### 4c Security review (re-run)

**N/A** — `b9e2c7c` does not touch `cli.py`, sbatch, secrets, or auth surfaces. Prior slice **4c PASS** (low defense-in-depth items on `cli.py`) remains authoritative.

---

## Documentation reconciliation (2026-12-10)

Per [post-implementation review §8](../../post_implementation_reviews/2026-12-10-perception-imagery-latent-ablation-s1-s4-ip3-s2-preprocess-review.md): §4b row 34 correctly states `s2_preprocess.sbatch` **passes `--overwrite`** (since `2bc1ad6`); operational/idempotency authority includes remediation commit **`b9e2c7c`**. Gate diff ranges: initial `e4a3648..2bc1ad6`, remediation `2bc1ad6..b9e2c7c`.

## Recommendation

**PIR:** `post_implementation_reviews/2026-12-10-perception-imagery-latent-ablation-s1-s4-ip3-s2-preprocess-review.md` (**`de8cae9`**) — acceptable with reconciliation → **`documentation-reconciliation`** per review §8.