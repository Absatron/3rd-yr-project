# Implementation quality gate (re-run): T-014 production S1 + M1 ROI formalization

**Date:** 2026-12-10  
**Plan:** [implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-implementation-plan.md](../implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-implementation-plan.md) (T-012, T-013, T-014)  
**Execution log:** [implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-execution-log.md](../implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-execution-log.md) (§2026-12-10 T-014 closeout; IQG unblock `25f8aa5` / `e4a3648`)  
**Prior gate:** [2026-12-10-t014-m1-roi-track-b-ingest-implementation-quality-gate.md](./2026-12-10-t014-m1-roi-track-b-ingest-implementation-quality-gate.md) (**FAIL** — T-013 synthetic e2e regression)  
**Diff mode:** range `fa559fe..e4a3648` (fix slice includes full T-014/M1 ROI checkpoint chain through regression fix)  
**Baseline / range end SHAs:** `fa559fed664be98ca072e3ba5628a6d50da04dce` → `e4a3648936aff067033e8467e5a9f245058ab898` (`25f8aa5` fixture fix, `e4a3648` log)  
**Laptop HEAD at verification:** `3279a4c` (IP-3 S2 commits after `e4a3648`; ingest unit tests unaffected)  
**Verdict:** **PASS**

## 4a Verification

| Check | Command / criterion | Result | Notes |
|-------|---------------------|--------|-------|
| T-012 / T-013 unit tests (betas reader) | `python3 -m pytest tests/unit/test_betas_reader.py -q` | **PASS** (6/6) | Re-run 2026-12-10; includes `test_parity_nsd_hdf5_nifti_axis_mismatch` |
| T-013 synthetic S1 e2e (plan § T-013) | `python3 -m pytest tests/unit/test_ingest_cli_s1.py -q` | **PASS** (3/3) | **Prior FAIL cleared** by `25f8aa5` (NSD-aligned NIfTI stack + HDF5 spatial transpose in `s1_layout`) |
| Combined ingest slice tests | `python3 -m pytest tests/unit/test_ingest_cli_s1.py tests/unit/test_betas_reader.py -q` | **PASS** (9/9 in 1.46s) | Matches executor laptop claim |
| T-014 CSF: 8× `s1_report.json` `pass: true` | Prior gate `ssh csf3` spot-check | **PASS** (8/8) | **Cited unchanged** — fix commits touch laptop tests/fixtures only; production artifacts not invalidated |
| T-014 CSF: processed HDF5 outputs | Prior gate `ls` scratch paths | **PASS** (8/8) | Cited unchanged |
| T-014 Slurm outcomes | Prior gate `sacct` remediated chain | **PASS** | Cited unchanged (`26268040` / `26268187` / `26269125`) |
| T-013 real-data voxel band R1 [13k–16k] | CSF `s1_report.json` | **WARN** | subj06 `voxel_count` = **17907** still undocumented — optional hygiene (same as prior gate) |
| M1 ROI scripts + `s1_run.py` ROI preflight | Prior gate code review | **PASS** | Cited unchanged (`scripts/csf/sync_m1_roi*`, fail-fast `FileNotFoundError`) |

## 4b Bugbot

**Mode:** `bugbot` subagent (`composer-2.5`), `Diff: natural language`, scope `fa559fe..e4a3648` ([eb576852](eb576852-de38-48c6-b30b-bb2e87e9c852)).

| Severity | Location | Finding | Status |
|----------|----------|---------|--------|
| — | `mirage_ablation/ingest/betas.py` + `tests/unit/test_ingest_cli_s1.py` | Production NSD parity via `_masked_nifti_native_vector` + unit axis-mismatch test; **25f8aa5** restores synthetic e2e without weakening real-data checks | **fixed** (prior gate High) |
| **Medium** | `mirage_ablation/ingest/s1_run.py` ~L236–270 | On parity failure (`pass: false`, exit 1), **`os.replace` still promotes** final `perception.h5` / `imagery.h5` paths — misleading artifacts for retries/consumers | **open** (follow-up; not slice regression) |
| **Low** | `tests/` | No unit test for missing `nsdgeneral.nii.gz` ROI preflight | **open** |
| **Low** | `test_ingest_cli_s1.py` `s1_layout` | Synthetic imagery HDF5 not axis-transposed like perception; smoke not imagery parity-gated | **open** (pre-existing) |
| **Low** | `parity_check_session_trial` | Missing paired NIfTI → `FileNotFoundError` (no skip) | **open** (acceptable if pairs always synced) |

No **High** severity findings remain in the slice.

## 4c Security review

**N/A** — CSF sync wrappers and ingest I/O only; no auth, secrets in repo, API routes, or client bundles.

## Blockers before PIR (step 5)

- **None** for this slice. Prior blocker (T-013 ingest CLI pytest red) is **resolved**.

**Non-blocking follow-ups** (route `execute-implementation-plan` or backlog):

1. Guard or skip `os.replace` when `s1_report.json` `pass` is false.
2. Optional: `test_s1_missing_roi_raises`; subj06 voxel-band note in execution log.

## Recommendation

**Proceed to `post-implementation-review`** for T-014 + M1 ROI formalization slice.

Artifacts: plan and execution log paths above; CSF `s1_report.json` / HDF5 under scratch `runs/20261210-s1-shared-subjNN/`; this report.