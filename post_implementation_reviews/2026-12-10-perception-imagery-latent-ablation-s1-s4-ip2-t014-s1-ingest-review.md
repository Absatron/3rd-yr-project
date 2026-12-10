# Post-Implementation Review: IP-2 T-014 Production S1 Ingest (+ M1 ROI)

**Date:** 2026-12-10  
**Reviewer:** AI-assisted (post-implementation-review subagent)  
**Scope:** **IP-2 exit slice** — T-012/T-013 production behaviour as exercised on CSF, **T-014** (8/8 subjects), **M1 ROI** formalization and remediation; excludes **IP-3 S2** (T-020–T-024)  
**Problem definition equivalent:** [`docs/workflow_stages/pipeline_definitions/2026-09-06-perception-imagery-latent-ablation-pipeline-definition.md`](../docs/workflow_stages/pipeline_definitions/2026-09-06-perception-imagery-latent-ablation-pipeline-definition.md) (Stage S1)  
**Solution design:** [`docs/workflow_stages/model_designs/2026-09-06-perception-imagery-latent-ablation-option-3.md`](../docs/workflow_stages/model_designs/2026-09-06-perception-imagery-latent-ablation-option-3.md) (Track B ingest; R3 parity semantics)  
**Implementation plan:** [`implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-implementation-plan.md`](../implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-implementation-plan.md) (Phase 1 — T-012, T-013, T-014, T-015; milestone IP-2)  
**Execution report:** [`implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-execution-log.md`](../implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-execution-log.md) (§2026-12-10 T-014 closeout, §Ad-hoc changes, amendment D-T014-pilot)  
**Quality gate:** [`docs/quality_gates/2026-12-10-t014-m1-roi-track-b-ingest-implementation-quality-gate-rerun.md`](../docs/quality_gates/2026-12-10-t014-m1-roi-track-b-ingest-implementation-quality-gate-rerun.md) (**PASS**); prior FAIL [`docs/quality_gates/2026-12-10-t014-m1-roi-track-b-ingest-implementation-quality-gate.md`](../docs/quality_gates/2026-12-10-t014-m1-roi-track-b-ingest-implementation-quality-gate.md)  
**Git slice (IQG):** `fa559fe..e4a3648` (parity/regression chain through `25f8aa5`); CSF production commits include `10c7517`, `80979ca`, `0127fdf` per execution log  

---

## 1. Review Scope & Method

- **Implementation version:** T-014 production closeout on CSF (jobs **26268040**, **26268187**, **26269125**); code paths in `mirage_ablation/ingest/betas.py`, `s1_run.py`, `scripts/csf/s1_ingest.sbatch`, `scripts/csf/sync_m1_roi*`.
- **Artifacts examined:** Execution log amendments and closeout tables; `runs/registry.yaml` (`s1_ingest_*`, `m1_roi_sync`, `implementation_decisions` D-T014-pilot, D_B14, M1 milestones); IQG initial FAIL + rerun PASS; on-disk repo code and sbatch; `docs/execution/data-and-compute-prerequisites.md`, `docs/CSF/csf-environment.md`; analysis memos under `docs/analysis/2026-12-10-t014-*`; laptop unit tests referenced in IQG (`tests/unit/test_betas_reader.py`, `tests/unit/test_ingest_cli_s1.py`). **Not re-SSH’d to CSF** in this review — production PASS cites prior gate `ssh csf3` verification.
- **Comparison approach:** Plan acceptance criteria vs execution log claims vs code/sbatch/registry; classify deviations as recorded (log/registry) vs unrecorded; disposition emergent work (performance/parity/ROI) without re-judging investigator approvals (B14, D-T014-pilot).

---

## 2. Summary of Findings

| Category | Count |
|---|---|
| Recorded deviations (execution log, ad-hoc, amendments, registry) | 14 |
| Unrecorded deviations (found in this review) | 6 |
| Emergent developments | 8 |
| Documentation gaps (living docs still stale vs reality) | 7 |

---

## 3. Plan vs Execution Report

| Planned item | Execution outcome | Recorded in log? | Notes |
|---|---|---|---|
| **T-012** mask/beta reader (`iter_session_betas`, ÷300, generator) | **Different / PASS** | Yes (§Ad-hoc) | Session-level vectorized `_masked_beta_matrix` + single HDF5 read per session (replaces per-trial `betas[t]` after OOM investigation). Parity path adds `_masked_nifti_native_vector` (`80979ca`). Laptop **6/6** betas tests. |
| **T-013** S1 CLI/writer (atomic writes, parity probes, NaN gate) | **Different / PASS** | Yes | Chunked `_count_dataset_nans`; stderr session progress. Synthetic e2e regressed after parity fix; fixed **`25f8aa5`** (NSD axis pairing in fixtures). IQG rerun **3/3** CLI unit tests. |
| **T-014** `s1_ingest.sbatch` + 8× production run | **Different / PASS (8/8)** | Yes | Not a single clean array 8/8 `0:0`: remediation chain (ROI FAIL → cancel 3–8 → **26268187** → subj04 git pull FAIL → **26269125_4**). All subjects PASS per closeout table. |
| **T-014** partition `-p serial` (plan default; OOM → `multicore_small`) | **Different** | Yes | All successful S1 jobs on **`multicore_small -n 4 --mem=16G`** (pilot + production). Serial failed OOM on pilot (**26206673**). |
| **T-015** CSF smoke (`test_s1_real_data`, `_smoke/`, sessions 1–2) | **Superseded** | Yes (amendment **D-T014-pilot**) | Investigator-approved: **T-014 pilot array=1** on v3 full sessions → production layout on scratch. T-015 job **26202382** still PASS for trial tables. |
| **T-014** acceptance: run records copied to repo `runs/` | **Not done** | Partially | Reports and `run.json` live on **scratch** (`runs/20261210-s1-shared-subjNN/`); repo `runs/` has only `registry.yaml`, `execution_log.md`, format probe JSON — **no** copied S1 run records. |
| **T-014** acceptance: 8× `s1_report.json` PASS, zero NaN, parity | **PASS** | Yes | IQG cites scratch paths; nan 0; parity session1 pass on all subjects. |
| **M1 ROI** (not a numbered plan task) | **Formalized + remediated** | Yes | Ad-hoc `aws s3 sync` subj02–08 after **26268040_2**; then `sync_m1_roi.{sh,array,subj}.sbatch` + `s1_run.py` preflight; registry `m1_roi_sync`. |
| **IP-2 milestone** (“8 subjects ingested; s1_report PASS ×8”) | **PASS** | Yes | Registry `M1_data_ready.s1_neuro_ingest_complete: true`; execution log verdict T-014 PASS. |

**Stale execution-log rows:** Earlier sections still show “T-014 BLOCKED (scaffold only)” and “IP-2 BLOCKED for T-014 production” — superseded by §2026-12-10 closeout. Treat closeout + registry as authoritative.

---

## 4. Execution Report vs Actual Implementation

| Area | Expected (per plan/report) | Actual implementation | Recorded? |
|---|---|---|---|
| `scripts/csf/s1_ingest.sbatch` | Production-ready; `-p serial`; CLI without forced overwrite | `#SBATCH -p serial` in file, but **production submit overrides** to `multicore_small`; CLI includes **`--overwrite`** (not in plan sbatch snippet); header comment still says **“scaffold — submit only after T-004b”** | Partially |
| Beta session read | Stream masked betas; one session in memory | `iter_session_betas` loads **full session** `f["betas"][...]` once, yields `(T, V)` matrix — matches ad-hoc perf fix; still one session resident | Yes |
| Parity HDF5 vs NIfTI | Exact on trials 0, 374, 749 | HDF5 uses `voxel_order` transpose; NIfTI uses **native** layout via `_masked_nifti_native_vector` | Yes |
| S1 fail-safe on parity/NaN | Plan T-013: interrupted write leaves no final path; non-zero exit on FAIL | `run_s1_subject` writes `s1_report.json` then **`os.replace` promotes HDF5/parquet/mask even when `pass: false`**; CLI returns exit 1 | Yes (pilot incident); Bugbot **open** in IQG |
| ROI preflight | (Added during T-014) | `FileNotFoundError` with pointers to `sync_m1_roi_*` before ingest | Yes |
| M1 ROI sync | Prerequisite docs | `sync_m1_roi.sh` with `aws s3 sync --delete`, retries; array on **`serial`** | Yes |
| Registry job graph | Single production array | `s1_ingest_production_array` partial + `s1_ingest_production_array_2_8` + subj04 resubmit | Yes |
| Laptop test contract | T-013 synthetic e2e green before PIR | Initial IQG **FAIL**; fixed `25f8aa5` / `e4a3648`; rerun **PASS 9/9** | Yes |
| Voxel band R1 [13k–16k] | Explain if outside band | **subj06 `voxel_count` = 17907** in CSF reports — not explained in execution log | IQG WARN only |
| Repo provenance copies | Eight run records under `runs/` | **Absent** on laptop repo | No |

---

## 5. Unrecorded Deviations (Critical)

| Deviation | Impact | Why it matters | Recommended action |
|---|---|---|---|
| **T-014 acceptance:** run records not copied from scratch to repo `runs/` | Medium | Plan §T-014 and plan §6 step 6 require git-tracked run records for reproducibility and Track A/B provenance; only scratch + registry pointers exist. | `documentation-reconciliation` + operational playbook: rsync/copy policy; optional `execute-implementation-plan` task to archive 8× `run.json` + `s1_report.json` into repo or document scratch-only authority. |
| `s1_ingest.sbatch` header still labels job **scaffold / pre-T-004b** | Low | Misleading for future agents; production already ran at scale. | Update sbatch comment block via documentation-reconciliation → implementation plan cross-ref. |
| **`--overwrite` baked into production sbatch** | Low–medium | Plan describes refuse-overwrite default; production reruns require explicit overwrite — not documented in plan T-014 text. | Amend T-014 description: production sbatch passes `--overwrite` after investigator-approved reruns. |
| **subj06 voxel count 17 907** vs R1 band | Low–medium | May be valid nsdgeneral extent for that subject; without note, downstream gates may treat as MIRAGE mismatch. | Record in execution log or `s1_report` schema note; reconcile R1 band wording (“typical” vs hard FAIL). |
| **Execution log mid-file status vs closeout** | Low | Readers may think T-014 still blocked. | Reconcile header/milestone rows (documentation-reconciliation). |
| IQG pass cites **`3279a4c` HEAD** with commits after slice end | Low | IP-3 commits on `main` after `e4a3648`; ingest tests unchanged but provenance narrative mixed. | Clarify in registry which git SHA is **T-014 production ingest** authority (`0127fdf` on CSF per log). |

---

## 6. Emergent Developments

| Development | Trigger | Current state | Should be documented as |
|---|---|---|---|
| Per-trial HDF5 I/O → session batch read | Pilot **26207001** cancel / **26266949** perf | Shipped in `betas.py` / `s1_run.py` | **Accepted behaviour** — amend T-012 description (one read per session, vectorized mask) |
| NIfTI/HDF5 axis parity split | Pilot **26266949** parity FAIL | `_masked_nifti_native_vector` | **Accepted behaviour** — cite in plan R3 / parity section |
| Synthetic fixture NSD axis pairing | IQG FAIL post-`80979ca` | `test_ingest_cli_s1.py` `s1_layout` transpose | **Accepted test contract** |
| M1 ROI as separate sync track | **26268040_2** missing `nsdgeneral` | Formal scripts + registry `m1_roi_sync` | **Accepted ops prerequisite** |
| D-T014-pilot replaces T-015 smoke | Investigator Abdullah 2026-12-09 | Recorded decision | **Accepted governance deviation** |
| B14 full array approval | Pilot **26267574** PASS | Recorded `D_B14_t014_full_array` | **Accepted governance** |
| Promote outputs on failed `pass` | Parity pilot failure | Code unchanged | **Technical debt / follow-up** (IQG Bugbot Medium) |
| Remediation job chain vs single sbatch | ROI + git pull failures | Registry subject_pass table | **Accepted operations pattern** |

---

## 7. Validation Enablement Review

**N/A** — scientific dual-track ingest milestone; no product validation strategy in scope.

---

## 8. Documentation Reconciliation Actions

| Document | Change needed | Reason |
|---|---|---|
| `implementation_plans/…-s1-s4-ingest-implementation-plan.md` § **T-012** | Describe session-batch HDF5 read + `_masked_beta_matrix`; parity NIfTI native vs HDF5 transposed paths | Matches shipped code; ad-hoc fix is permanent |
| Same plan § **T-014** | Document production partition policy (`multicore_small -n 4 --mem=16G` default for S1 after serial OOM); `--overwrite` on sbatch; remediation pattern (partial array resubmit); **optional** run-record copy vs scratch authority | Plan still implies serial-only success path |
| Same plan § **T-015** | Cross-reference **D-T014-pilot**: CSF smoke intent fulfilled by T-014 pilot when D1=v3 | Avoid contradictory “must run test_s1_smoke” |
| `implementation_plans/…-execution-log.md` | Retire stale “T-014 BLOCKED / scaffold” rows or add pointer to §2026-12-10 closeout | Internal consistency |
| `scripts/csf/s1_ingest.sbatch` (comment only — via reconciliation spec to executor) | Replace “scaffold” header with production status, note partition override at submit time | Unrecorded misleading comment |
| `docs/CSF/csf-environment.md` | Add **S1 ingest** row: default `multicore_small` for T-014 (contrasts with serial preference for sync jobs) | Aligns with executed jobs vs §M1 serial bias |
| `runs/registry.yaml` | Optional: `t014_production_git_commit: 0127fdf`; subj06 voxel note | Provenance clarity (IQG WARN) |
| `AGENTS.md` / plan §6 | State whether S1 `run.json` + `s1_report.json` must be copied to laptop repo or scratch is SoT | Closes T-014 checkbox gap |

---

## 9. Risks Introduced by Deviations

| Risk | Source | Likelihood | Impact | Mitigation |
|---|---|---|---|---|
| Consumers trust production HDF5 after failed parity/Nan gate | `os.replace` before CLI exit 1 | Low (8/8 PASS) | Medium on future partial fails | Follow-up: skip promote on `pass: false` (IQG item 1) |
| Missing ROI on new scratch clone | T-004b excludes ROI | Medium | High (fast FAIL) | Enforce `sync_m1_roi_array` in prerequisites (documented) |
| Provenance gap for manuscript/Track B | Run records not in repo | Medium | Medium | Copy or document scratch archival policy |
| Voxel count band confusion (subj06) | Undocumented 17k voxels | Low | Low–medium | Log explanation or cite NSD release note |
| Agent resubmits serial S1 → OOM | Plan default serial | Medium | Medium | csf-environment S1 partition guidance |

---

## 10. Suitability for Future Changes

- **Is the current documentation sufficient for safe modification?** **Partially.** Living prerequisites (`data-and-compute-prerequisites`, ROI sync, registry job graph) are strong; **implementation plan T-014/T-012 text and sbatch comments lag executed reality**; run-record location ambiguous.
- **Missing for safe IP-4+ work:** Clear git SHA for production S1 attrs in HDF5; repo or scratch policy for `runs/20261210-s1-shared-*`.
- **New design/plan required?** **No** for continuing IP-3/IP-4 — reconcile docs only. **No** unapproved science change detected in S1 outputs (8/8 PASS, parity green on CSF).

---

## 11. Final Assessment

| Criterion | Verdict |
|---|---|
| Production S1 ingest (T-014) meets plan **functional** acceptance (8 subjects, PASS reports, v3, zero NaN, parity on CSF) | **Yes** (via IQG + execution log; artifacts on scratch) |
| Laptop Track B contract tests for slice | **Yes** (IQG rerun PASS 9/9) |
| Implementation matches **written** plan/sbatch literally | **No** (partition, reader I/O, pilot substitution, run-record copy) |
| All deviations recorded | **No** (run-record copy, sbatch scaffold comment, subj06 band, `--overwrite` in sbatch) |
| Documentation fit for future work without tribal knowledge | **Partial** — reconciliation required |

### Readiness verdict

**Acceptable to proceed** with **IP-3/IP-4** work that **consumes** `data/processed/betas/subjNN/` on scratch, contingent on **`documentation-reconciliation`** applying §8 actions.

**Not blocking:** IQG **PASS**; investigator gates (B14, D-T014-pilot) recorded.

**Recommended routing:**
1. **`documentation-reconciliation`** — apply §8 reconciliation table.
2. **`execute-implementation-plan`** (backlog, non-blocking) — guard `os.replace` when `s1_report.pass` is false; optional unit test for missing ROI; optional archive of 8× run records to repo.

### Required Follow-Up Actions

1. Run **`documentation-reconciliation`** with this review path as authority.
2. Decide and record **run-record provenance policy** (repo copy vs scratch-only) and close T-014 plan checkbox accordingly.
3. Schedule **code follow-up** for parity-fail promote behaviour (IQG 4b Medium).
4. Document **subj06 voxel_count** relative to R1 band or deviation register.