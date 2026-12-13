# Post-Implementation Review: B15 Track A S12 gate enablement

**Date:** 2026-12-11  
**Reviewer:** AI-assisted (post-implementation-review subagent)  
**Scope:** **B15 only** — ad-hoc enablement slice for **mirage_dataset** materialisation, TA.2–TA.5 driver (`track_a_gate.sh`, papermill, Slurm), `evaluation.reproduction_gate`, HF stimulus acquire (**T-B15-6**), TA.4→TA.5 metrics bridge (**T-B15-7**). **Not** full **B8** vendoring (prerequisite **PASS** @ TA.1); **not** CSF materialise/preflight Slurm, **not** GPU train/inference/eval, **not** operational **M2** / **HG-2** sign-off.  
**Problem definition equivalent:** [docs/workflow_stages/pipeline_definitions/2026-09-06-perception-imagery-latent-ablation-pipeline-definition.md](../docs/workflow_stages/pipeline_definitions/2026-09-06-perception-imagery-latent-ablation-pipeline-definition.md) (S12 gate boundary, data contracts)  
**Solution design:** [docs/workflow_stages/model_designs/2026-09-06-perception-imagery-latent-ablation-option-3.md](../docs/workflow_stages/model_designs/2026-09-06-perception-imagery-latent-ablation-option-3.md) (Track A authoritative S12, notebook logic frozen)  
**Implementation authority:** [docs/workflow_stages/execution_plans/2026-09-10-perception-imagery-latent-ablation-execution-plan.md](../docs/workflow_stages/execution_plans/2026-09-10-perception-imagery-latent-ablation-execution-plan.md) § Track A **TA.2–TA.5**; study execution log blocker **B15**  
**Execution report:** [docs/implementation_plans/2026-12-11-b15-track-a-s12-gate-enablement-execution-log.md](../docs/implementation_plans/2026-12-11-b15-track-a-s12-gate-enablement-execution-log.md) (T-B15-1–T-B15-7; no standalone `*b15*plan.md`)  
**Quality gates:** Initial **FAIL** [docs/quality_gates/2026-12-11-b15-track-a-s12-gate-enablement-implementation-quality-gate.md](../docs/quality_gates/2026-12-11-b15-track-a-s12-gate-enablement-implementation-quality-gate.md) (4b **High**: missing `reconstruction_table.csv` contract); authoritative **PASS** [docs/quality_gates/2026-12-11-b15-track-a-s12-gate-enablement-implementation-quality-gate-rerun.md](../docs/quality_gates/2026-12-11-b15-track-a-s12-gate-enablement-implementation-quality-gate-rerun.md) (T-B15-7 remediation; **13** laptop pytest)  
**Registry:** `runs/registry.yaml` → `tracks.A`, `tracks.A.b15_iqg`, `tracks.A.gate_steps`, `tracks.A.stimulus_hf`, `milestones.M2_track_a_gate_pass`  
**Design/ops authority:** `configs/track_a/paths.yaml`, vendored `track_a/*.ipynb` (B8), `configs/track_a/gate_run.yaml`, `configs/track_a/gate_reference.yaml`  
**Git reviewed:** baseline `b7746ab8aad64842e48f8a22915ebf0c8bfe34d7` → **uncommitted laptop slice**; `checkpoint_commit` **waived** per investigator brief  

**Operational OUT OF SLICE (explicit):** CSF `track_a_materialise.sbatch` + preflight **PASS**; full TA.2–TA.5 GPU chain and human **HG-2** — route **`execute-experiment`** after commit/push.

---

## 1. Review Scope & Method

- **Implementation version:** Uncommitted delta from `b7746ab8…` (B15 slice; mixed working tree per IQG slice-boundary **WARN**).
- **Artifacts examined:** `mirage_ablation/track_a/{materialise,preflight,paths,stimulus_pkl3,acquire_stimuli,metrics_aggregate,cli}.py`; `evaluation/reproduction_gate.py`; `configs/track_a/{paths,gate_run,gate_reference}.yaml`; `scripts/{track_a_gate.sh,track_a_papermill.py}`; `scripts/csf/track_a_{materialise,train,inference,eval,gate}.sbatch`; `scripts/csf/hf_selective_download.py` (`track_a_stimuli`); unit tests `tests/unit/test_track_a_{paths,stimulus_pkl3,acquire_stimuli,metrics_aggregate}.py`, `tests/unit/test_reproduction_gate.py`; B15 execution log; both IQG reports; `runs/registry.yaml`; `runs/execution_log.md` B15 lines; `docs/CSF/csf-environment.md` B15 section; `runs/20261211-s12-gate-setting_a-combined/run.json` (stale preflight record).
- **Out of scope:** End-to-end notebook execution on CSF; scratch byte audit of materialised `mirage_dataset`; Track B S5+; frozen upstream science edits.
- **Comparison approach:** Execution plan TA.2–TA.5 acceptance vs B15 execution log vs on-disk code/tests vs IQG 4a–4c; classify recorded vs unrecorded deviations; assess M2 blocker truth vs delivered enablement.

---

## 2. Summary of Findings

| Category | Count |
|---|---|
| Recorded deviations (B15 execution log § Deviations, T-B15-7, IQG narrative) | 3 operative |
| Unrecorded deviations (found in this review) | 8 |
| Emergent developments | 6 |
| Documentation reconciliation actions | 11 |

---

## 3. Plan vs Execution Report

| Planned item (exec plan TA.2–TA.5 / study B15) | Execution outcome | Recorded in log? | Notes |
|---|---|---|---|
| **mirage_dataset** layout for notebooks (`data_path`) | **PASS** (code); CSF run **PENDING** | Yes (T-B15-1) | HDF5/symlink/pkl3 mapping documented; laptop materialise not run |
| **TA.2** ridge training via `Train.ipynb` | **PASS** (driver scaffold) | Yes (T-B15-2) | `track_a_papermill.py` + `track_a_train.sbatch`; not executed on GPU |
| **TA.3** imagery inference | **PASS** (driver scaffold) | Yes (T-B15-2) | Same pattern |
| **TA.4** metrics → `…/metrics/reconstruction_table.csv` | **Different then remediated / PASS** | Yes (T-B15-7) | Notebook still writes MIRAGE `tables/*`; **aggregator** builds contract CSV (IQG initial **High** → fixed) |
| **TA.5** `evaluation.reproduction_gate` | **PASS** (module + config) | Yes (T-B15-3) | `gate_reference.yaml` tolerances; unit tests synthetic only |
| **imagery_stimuli_18.pt** on scratch for gate | **Partial** | Yes (T-B15-6) | HF staging **verified** on CSF login; **not** in `data/mirage_dataset` until materialise |
| **Living docs** (registry, CSF, study log) | **PASS** | Yes (T-B15-5) | `tracks.A.b15_iqg`, `gate_steps`, stimulus pins |
| **Verification (T-B15-4)** | **PARTIAL** | Yes | Laptop pytest; CSF materialise/preflight deferred |
| **IQG** before PIR | **FAIL** then **PASS** | Yes | `tracks.A.b15_iqg.overall_verdict` |
| **M2 / HG-2** | **Not claimed** | Yes | Log § Summary **INCOMPLETE** until operational gate |

**Execution log internal inconsistencies:**

| Field | Stale location | Authoritative |
|---|---|---|
| `Date completed` | B15 log header: **In progress** | Slice **implementation** complete @ IQG **PASS**; **operations** still open (CSF materialise, TA.2–TA.5 GPU) |
| Pre-execution “HF manifests” | B15 log § Pre-Execution: `imagery_stimuli_18.pt` not on selective manifests | T-B15-6: `reesekneeland/umn-imagery` @ `d4db192b…` with sha pin |
| T-B15-4 pytest count | § T-B15-4: **4 passed** | IQG re-run + T-B15-6/7: **13 passed** (authoritative for gate) |
| Task ordering | T-B15-6 recorded **after** T-B15-7 | Chronological work order inverted in log only |

---

## 4. Execution Report vs Actual Implementation

| Area | Expected (per plan/report) | Actual implementation | Recorded? |
|---|---|---|---|
| Notebook source unchanged | MIRAGE fidelity | Ephemeral copies patched in `track_a_papermill.py`; vendored `track_a/*.ipynb` untouched | Yes (deviations register) |
| TA.4 output path | Exec plan: notebook writes `reconstruction_table.csv` | Eval notebook cwd `mirage_src`; CSV via `metrics_aggregate` + `--step aggregate-metrics` | Yes (T-B15-7) |
| Preflight metrics file | Required before TA.5 in strict reading | `preflight.py` marks `reconstruction_table.csv` **optional** until eval | Yes (initial IQG finding; intentional until eval) |
| `gate_run.yaml` `eval.tables_dir` | Execution log mentions optional override | Defaults to `{mirage_src}/tables` via `resolve_tables_dir` | Partial (code default; yaml omits keys) |
| HF acquire pins | `paths.yaml` → `stimulus_assets` | `acquire_stimuli.py` + materialise auto-fetch; `hf_selective_download` profile `track_a_stimuli` | Yes |
| `papermill` dependency | TA.2–TA.5 driver | `requirements-track-a.txt` `papermill>=2.4.0` | Yes |
| B8 `verify-env`-only gate | B8 boundary (historical) | `track_a_gate.sh` now full step enum including `aggregate-metrics` | Implicit (B15 extends B8 scaffold) |
| CSF materialise + preflight | T-B15-4 acceptance | **Not run** on cluster @ slice | Yes |
| `runs/20261211-s12-gate-setting_a-combined/run.json` | Reflects current enablement | Still lists blockers “TA.2–TA.5 not implemented”, “reproduction_gate absent” | **No** |
| `tracks.A.post_implementation_review` | Traceability (cf. B8 PIR) | Still points at **B8** review path only | **No** |
| `registry` `runs:` / gate run record | Operational experiment logging | `run.json` @ `git_commit` **1d3ccab** predates B15 slice | Partial |
| IQG pytest invocation | Reproducible verify | IQG documents `python3 -m pytest` from repo root (bare `pytest` fails import) | IQG only |

---

## 5. Unrecorded Deviations (Critical)

| Deviation | Impact | Why it matters | Recommended action |
|---|---|---|---|
| Stale `run.json` blockers | Investigators/agents may believe driver/eval still missing | Contradicts `tracks.A.status: gate_driver_ready` and IQG **PASS** | Reconciliation: refresh or supersede `runs/20261211-s12-gate-setting_a-combined/run.json` after first real gate attempt |
| B15 log pre-execution HF note vs T-B15-6 | Confusing provenance for stimulus asset | Same file asserts both “cannot HF” and successful HF path | Strike or footnote pre-execution row; point to `stimulus_assets` |
| T-B15-4 frozen at “4 passed” | Understates verification surface | Later tasks add acquire + aggregate tests | Mark T-B15-4 superseded by IQG 13-test bundle or update counts |
| No `b15_pir` / `tracks.A.b15_post_implementation_review` | Weaker traceability vs IP-5/B8 pattern | Registry has `b15_iqg` but no PIR pointer yet | Add pointer to this file |
| Mixed uncommitted tree (B8 log, other PIR, `runs/track_a_gate/`) | Checkpoint scope risk | IQG **WARN** — non-B15 paths in tree | Investigator-scoped commit; IQG already flagged |
| `milestones.M2.ta2_ta5_preflight_at` dated with `verdict: BLOCKED` | Could be read as “preflight ran” | Date present but operational preflight on materialised tree not done | Clarify field semantics (login probe vs Slurm preflight PASS) |
| Ad-hoc **T-B15-7** not in original T-B15-1..5 brief | Plan traceability gap | Emerged from IQG **FAIL** | Accept as remediation task; cross-link IQG → log § T-B15-7 |
| TA.4 delivery split (TSV → aggregator → CSV) vs exec plan single notebook output | Future agents may edit notebook instead of bridge | Fidelity-preserving pattern but literal exec plan wording differs | Record in execution plan living addendum or registry `implementation_decisions` note |

---

## 6. Emergent Developments

| Development | Trigger | Current state | Should be documented as |
|---|---|---|---|
| IQG **FAIL** → **T-B15-7** metrics bridge | 4b High TA.5 input contract | **Fixed**; re-gate **PASS** | Accepted remediation (execution log + `b15_iqg.remediation`) |
| HF `umn-imagery` selective sync | Stimulus not in MIRAGE root listing | **Coded**; CSF sha verified @ staging | Accepted authority (`paths.yaml` pins) |
| Materialise auto-HF when assets missing | Operator ergonomics | **Coded**; `--skip-hf-stimuli` escape hatch | Accepted |
| `aggregate-metrics` gate step | TA.5 ordering | In `gate_steps`, `track_a_gate.sbatch` before `gate` | Accepted operational step |
| Checkpoint commit waived | Investigator hold | `end_sha` unset; CSF home @ older commit until push | Accepted slice boundary |
| CSF chain deferred per slice | IQG enablement scope | 4a **DEFERRED** not **FAIL** | Accepted; **not** implementation incompleteness for IQG |

---

## 7. Validation Enablement Review

**N/A** — scientific pipeline enablement; no product validation strategy in scope.

---

## 8. Documentation Reconciliation Actions

| Document | Change needed | Reason |
|---|---|---|
| `docs/implementation_plans/2026-12-11-b15-track-a-s12-gate-enablement-execution-log.md` | Close **implementation** slice: IQG **PASS**, T-B15-7; distinguish **operational** open items; fix pre-execution HF note; align T-B15-4 pytest count | Header still “In progress” for whole slice |
| `runs/registry.yaml` → `tracks.A` | Add `b15_post_implementation_review: post_implementation_reviews/2026-12-11-perception-imagery-latent-ablation-b15-track-a-s12-gate-enablement-review.md`; optional `b15_baseline_sha` / checkpoint when committed | Agent traceability |
| `runs/registry.yaml` → `milestones.M2_track_a_gate_pass` | Clarify `ta2_ta5_preflight_*` vs pending Slurm materialise/preflight PASS | Avoid “preflight ran” misread |
| `runs/20261211-s12-gate-setting_a-combined/run.json` | Replace stale blockers or add `superseded_by` note pointing to B15 IQG **PASS** | §5 stale artefact |
| `runs/execution_log.md` | Optional footnote on line 557 `mirage_stimulus_assets_missing_on_scratch` vs current M2 blocker list | Narrative drift after T-B15-6 |
| `docs/CSF/csf-environment.md` | Mention `--step aggregate-metrics` in TA.2–TA.5 chain (registry `gate_steps` already lists it) | Parity registry ↔ operator doc |
| `docs/workflow_stages/execution_plans/2026-09-10-perception-imagery-latent-ablation-execution-log.md` | Add PIR path when reconciliation runs | Header already cites IQG **PASS** |
| Study execution log **B15** row | Link this PIR; keep “Partial” until CSF materialise + execute-experiment | Accurate M2 state |
| `docs/quality_gates/…-implementation-quality-gate-rerun.md` | Optional footnote: operational CSF still deferred at gate time | Prevent “M2 unblocked” misread |
| `implementation_decisions` or registry note | TA.4 contract CSV produced by `metrics_aggregate`, not notebook cell edit | Exec plan literal vs fidelity-preserving bridge |
| Investigator commit | Scoped B15 checkpoint; exclude unrelated dirty paths per IQG **WARN** | Reproducible `end_sha` |

---

## 9. Risks Introduced by Deviations

| Risk | Source | Likelihood | Impact | Mitigation |
|---|---|---|---|---|
| TA.5 fails after successful eval if aggregation skipped | Separate `aggregate-metrics` step | Medium | High (false HALT) | `track_a_gate.sbatch` runs aggregate before gate; papermill auto-aggregate on eval **PASS** |
| MIRAGE TSV column drift vs aggregator | Notebook table schema change | Low | High at M2 | Unit tests + first CSF eval smoke |
| Stale `run.json` blocks execute-experiment | Unupdated preflight artefact | Medium | Medium | Reconciliation §8 |
| Unpushed slice on CSF | Waived checkpoint | High until push | High (cluster runs old code) | commit/push → `git pull` before materialise sbatch |
| Mixed commit | IQG slice **WARN** | Medium | Medium | Scoped checkpoint |
| Aggregator `.csv` path read as TSV (`sep="\t"`) | MIRAGE naming quirk | Low | Medium if format changes | Validate on first real eval tables on CSF |

---

## 10. Suitability for Future Changes

- **Is the current documentation sufficient for safe modification?** **Partially** — `tracks.A.b15_iqg` **PASS**, `gate_steps`, and stimulus pins are authoritative for driver work; B15 execution log header, stale `run.json`, and missing PIR registry pointer lag closure.
- **If no, what is missing?** Committed `end_sha`; CSF materialise/preflight PASS evidence; refreshed gate run record; explicit TA.4 bridge note in living execution narrative.
- **Does the system diverge enough to require a new design or plan?** **No** — B15 is an operational enablement slice of the approved execution plan; GPU gate and **HG-2** remain **`execute-experiment`** scope.

---

## 11. Final Assessment

| Criterion | Verdict |
|---|---|
| Implementation matches B15 enablement scope (materialise CLI, driver, repro gate, HF acquire, metrics bridge) | **Yes** (uncommitted slice @ IQG re-run evidence) |
| IQG mandatory findings closed | **Yes** — re-gate **PASS**; 4b **High** remediated @ T-B15-7 |
| CSF materialise/preflight + TA.2–TA.5 GPU + **M2** / **HG-2** | **No** — **expected OUT OF SLICE** |
| All deviations recorded | **No** — eight items §5 |
| Documentation fit for commit → CSF materialise kickoff | **Yes** after §8 reconciliation |

### Adjudication — investigator / IQG context

| Item | Disposition | Rationale |
|---|---|---|
| IQG 4b High (TA.4 CSV contract) | **Fixed** @ T-B15-7 | `metrics_aggregate` + driver hooks |
| CSF materialise/preflight deferred | **Accepted** | IQG enablement boundary; logged open issues |
| Ephemeral notebook JSON patch | **Accepted** | Recorded deviation; notebook source frozen |
| TA.4 via aggregator vs notebook-direct CSV | **Accepted** | Preserves MIRAGE notebook logic; satisfies TA.5 input path |
| Waived checkpoint commit | **Accepted** | Investigator brief |
| Stale `run.json` | **Reconcile** | §5 — not acceptable as long-term authority |

### Overall verdict

**Acceptable with reconciliation** — B15 delivers the code, config, and laptop verification needed to run Track A **TA.2–TA.5** on CSF once the slice is committed and `mirage_dataset` is materialised. IQG **PASS** is authoritative for implementation quality. **M2** remains correctly **blocked** on operational materialise/preflight and the full GPU gate chain (**OUT OF SLICE** for this PIR). Living docs should close the B15 execution-log narrative, fix stale gate run metadata, and add registry PIR pointers (§8).

### Required follow-up actions

1. Route **`documentation-reconciliation`** with this review path; apply §8 (priority: B15 execution log closure, `tracks.A.b15_post_implementation_review`, stale `run.json`).
2. Investigator **commit/push** scoped B15 slice → CSF `git pull` → `sbatch scripts/csf/track_a_materialise.sbatch` → preflight **PASS**.
3. Route **`execute-experiment`** for TA.2–TA.5 GPU chain and **HG-2** human review after preflight **PASS**.

---

## Appendix — Acceptance spot-check

| Criterion | Evidence |
|---|---|
| Materialise module present | `mirage_ablation/track_a/materialise.py`, `cli.py` |
| Preflight checks | `mirage_ablation/track_a/preflight.py` (metrics CSV optional pre-eval) |
| Gate driver steps | `scripts/track_a_gate.sh` usage incl. `aggregate-metrics` |
| TA.5 module | `evaluation/reproduction_gate.py`, `configs/track_a/gate_reference.yaml` |
| Metrics bridge | `mirage_ablation/track_a/metrics_aggregate.py`; hooks in `track_a_papermill.py`, `track_a_gate.sbatch` |
| HF stimulus pins | `configs/track_a/paths.yaml` → `stimulus_assets` |
| Laptop verification | IQG re-run **13 pytest** **PASS** |
| IQG | Initial **FAIL**; rerun **PASS** 2026-12-11 |
| Registry | `tracks.A.b15_iqg.overall_verdict: PASS 2026-12-11` |
| M2 milestone | `status: blocked`; `mirage_dataset_materialised: false` |
| TA.2–TA.5 on scratch | **Not run** — operational OUT OF SLICE |