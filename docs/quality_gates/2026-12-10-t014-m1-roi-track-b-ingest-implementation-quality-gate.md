# Implementation quality gate: T-014 production S1 + M1 ROI formalization

**Date:** 2026-12-10  
**Plan:** [implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-implementation-plan.md](../implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-implementation-plan.md) (T-012, T-013, T-014)  
**Execution log:** [implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-execution-log.md](../implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-execution-log.md) (§2026-12-10 T-014 closeout)  
**Diff mode:** range `fa559fe..dce14f7` (parent of `10c7517` → checkpoint `dce14f7`)  
**Baseline / checkpoint SHAs:** `fa559fed664be98ca072e3ba5628a6d50da04dce` → `dce14f738bf11cd6ebe49c437db5d61c80441611`  
**Commits in range (7):** `10c7517`, `71c1d3a`, `89e0a17`, `80979ca`, `8cf8fe4`, `0127fdf`, `dce14f7` (includes log/docs commits beyond the four SHAs named in the gate request)  
**Verdict:** **FAIL**

## 4a Verification

| Check | Command / criterion | Result | Notes |
|-------|---------------------|--------|-------|
| T-012 unit tests (betas reader + parity) | `python3 -m pytest tests/unit/test_betas_reader.py -q` | **PASS** (6/6) | Matches executor claim (incl. NSD axis parity tests) |
| T-013 synthetic S1 e2e (plan § T-013) | `python3 -m pytest tests/unit/test_ingest_cli_s1.py -q` | **FAIL** (2/3) | `test_s1_smoke_writes_under_smoke`, `test_s1_refuses_overwrite` exit 1; `s1_report.json` `pass: false` (parity). **Same tests PASS at baseline `fa559fe`** → regression in slice |
| T-013 regression control | `git checkout fa559fe` + ingest CLI pytest | **PASS** (3/3) at baseline | Confirms failure introduced by `80979ca` / betas parity path, not pre-existing on main |
| T-014 CSF: 8× `s1_report.json` `pass: true` | `ssh csf3` → `~/scratch/.../runs/20261210-s1-shared-subjNN/s1_report.json` | **PASS** (8/8) | `pass: true`, `nan_perception` / `nan_imagery` = 0, `parity_session1.pass` = true per subject |
| T-014 CSF: processed HDF5 outputs | `ls` `data/processed/betas/subjNN/{perception,imagery}.h5` | **PASS** (8/8) | Non-zero sizes for all subjects |
| T-014 Slurm final outcomes | `sacct -j 26268040,26268187,26269125` | **PASS** (remediated) | Initial array had **26268040_2** FAIL (ROI), **26268187_4** FAIL (git pull); **26269125_4** COMPLETED `0:0` remediates subj04. Eight subjects PASS via retry chain — aligned with execution log, not literal single-job 8× `0:0` |
| T-013 real-data voxel band R1 [13k–16k] | Fields in CSF `s1_report.json` | **WARN** | subj06 `voxel_count` = **17907**; not documented in report as explained deviation (others in band) |
| M1 ROI scripts present | `scripts/csf/sync_m1_roi.{sh,array.sbatch,subj.sbatch}` | **PASS** | Matches plan ops formalization |
| `s1_run.py` ROI preflight | Code review | **PASS** | `FileNotFoundError` with sync script pointers before ingest |

## 4b Bugbot

**Mode:** In-place adversarial review (Bugbot subagent not invokable in this worker; same scope as `fa559fe..dce14f7`).

| Severity | Location | Finding | Status (open/fixed/waived) |
|----------|----------|---------|----------------------------|
| **High** | `tests/unit/test_ingest_cli_s1.py` + `mirage_ablation/ingest/betas.py` (`parity_check_session_trial`) | Parity fix (`_masked_nifti_native_vector`) is correct for real NSD pairing but **breaks synthetic S1 e2e fixtures**: HDF5 trials use `DEFAULT_VOXEL_ORDER` (2,1,0) transpose while fixture NIfTI stacks are native C-order; smoke run sets `pass: false` and CLI exits 1. Plan T-013 laptop acceptance requires synthetic e2e green. | **open** |
| **Medium** | `implementation_plans/…-execution-log.md` / gate hygiene | Executor logged T-012/T-014 CSF PASS without re-running full `test_ingest_cli_s1.py` after `80979ca`. | **open** |
| **Low** | `mirage_ablation/ingest/s1_run.py` | ROI preflight is production-appropriate; synthetic fixture already places `nsdgeneral.nii.gz` — failure mode is parity, not ROI. | **open** (informational) |
| **Low** | `scripts/csf/sync_m1_roi.sh` | `aws s3 sync --delete` on public NSD ROI prefix — correct for Tier-1; no path injection (`SUBJ` from Slurm array). | **open** (no issue) |

## 4c Security review

**N/A** — slice touches CSF sync wrappers and ingest I/O only; no auth, secrets in repo, API routes, or client bundles.

## Blockers before PIR (step 5)

1. **T-013 regression:** Restore `tests/unit/test_ingest_cli_s1.py` PASS on laptop (align synthetic NIfTI/HDF5 with NSD axis contract **or** document parity probe exemption for short synthetic sessions with explicit test-only voxel order).
2. **Optional hygiene:** Note subj06 voxel count vs R1 band in `s1_report.json` or execution log if reporting relies on [13k–16k] gate.

## Recommendation

**Do not proceed to `post-implementation-review`** for this slice until the T-013 synthetic e2e blocker is fixed and 4a ingest CLI pytest is re-verified.

Route **`execute-implementation-plan`** for a minimal fix + laptop pytest; then re-run this quality gate.

**CSF production T-014 outcome** (8/8 real ingest, jobs 26268040 / 26268187 / 26269125) is **credibly verified** independent of the laptop regression; treat production artifacts as valid while Track B laptop contract tests remain red.