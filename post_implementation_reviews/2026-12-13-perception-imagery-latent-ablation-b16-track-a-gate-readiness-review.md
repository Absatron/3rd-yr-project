# Post-Implementation Review: B16 Track A gate readiness (preventative hardening)

**Date:** 2026-12-13  
**Reviewer:** AI-assisted (post-implementation-review subagent)  
**Scope:** **B16 only** — fail-fast `verify-runtime` / `smoke` before `gpuL`, unified gate env (`track_a_gate_env.sh`), `python -m` papermill drivers, serial smoke Slurm, registry `gate_readiness`. **Not** full **S12** / **M2** / **HG-2**; **not** pilot train **26419488** outcome; **not** authorization of full TA.2–TA.5 `gpuL` dependency chain.  
**Problem definition equivalent:** [docs/workflow_stages/pipeline_definitions/2026-09-06-perception-imagery-latent-ablation-pipeline-definition.md](../docs/workflow_stages/pipeline_definitions/2026-09-06-perception-imagery-latent-ablation-pipeline-definition.md) (S12 operational boundary)  
**Solution design:** [docs/workflow_stages/model_designs/2026-09-06-perception-imagery-latent-ablation-option-3.md](../docs/workflow_stages/model_designs/2026-09-06-perception-imagery-latent-ablation-option-3.md) (Track A notebook logic frozen @ D7)  
**Implementation authority:** Investigator mandate 2026-12-13 (reactive GPU fix cycles); parent slice **B15** [post-implementation review](2026-12-11-perception-imagery-latent-ablation-b15-track-a-s12-gate-enablement-review.md); no standalone `*b16*implementation-plan.md` — tasks **T-B16-1–T-B16-6** in execution log  
**Execution report:** [docs/implementation_plans/2026-12-13-b16-track-a-gate-readiness-execution-log.md](../docs/implementation_plans/2026-12-13-b16-track-a-gate-readiness-execution-log.md)  
**Quality gate:** [docs/quality_gates/2026-12-13-b16-track-a-gate-readiness-implementation-quality-gate.md](../docs/quality_gates/2026-12-13-b16-track-a-gate-readiness-implementation-quality-gate.md) — **PASS** (commit `aa60af4` on `main`)  
**Registry:** `runs/registry.yaml` → `tracks.A.gate_readiness`, `tracks.A.b16_iqg`, `tracks.A.slurm_scripts`  
**Git reviewed:** baseline `47fe4bb9b65226b082ba8aa35618bef7576000f4` → `3e90441` (implementation + smoke registry); IQG pointer `aa60af4`

---

## 1. Review Scope & Method

- **Implementation version:** Four implementation commits (`fdd6dc9`, `52872ea`, `ba33483`, `3e90441`) plus IQG doc/registry (`aa60af4`). Current repo `HEAD` = `aa60af4`.
- **Artifacts examined:** `scripts/track_a_gate_env.sh`, `scripts/track_a_gate.sh`, `scripts/track_a_papermill.py` (shim), `mirage_ablation/track_a/{gate_env,notebook_runner,papermill_cli,verify_runtime}.py`, `scripts/csf/track_a_{smoke,train,inference,eval,materialise,gate}.sbatch`, `tests/unit/test_track_a_gate_env.py`, `requirements-track-a.txt`, `configs/environments/track_a.lock`, B16 execution log, IQG report, `runs/registry.yaml`, `runs/execution_log.md` B16 lines, `docs/CSF/csf-environment.md` B16 row.
- **Out of scope (per investigator brief):** Full S12 gate metrics; pilot train **26419488** COMPLETED/FAILED; investigator sign-off for full `gpuL` chain; live `sacct` on CSF for pilot.
- **Comparison approach:** Mandate / T-B16-* acceptance vs execution log vs on-disk code/tests vs IQG 4a–4c; classify recorded vs unrecorded deviations; assess readiness for `execute-experiment` smoke-gated submits only.

---

## 2. Summary of Findings

| Category | Count |
|---|---|
| Recorded deviations (execution log § Deviations + CSF evidence) | 1 operative (**D-B16-1**) |
| Unrecorded deviations (found in this review) | 6 |
| Emergent developments | 4 |
| Documentation reconciliation actions (minimal §8) | 4 |

---

## 3. Plan vs Execution Report

| Planned item (T-B16 / mandate) | Execution outcome | Recorded in log? | Notes |
|---|---|---|---|
| **T-B16-1** Single PYTHONPATH + `MIRAGE_ABLATION_*` contract | **PASS** | Yes | `track_a_gate_env.sh` + `gate_env.py`; 7 laptop pytest |
| **T-B16-2** `python -m` drivers + notebook argv builder | **PASS** | Yes | `notebook_runner.py`, `papermill_cli.py`; shim for legacy script path |
| **T-B16-3** `verify-runtime` + `smoke` (cells @ D7) | **PASS** (code + CSF smoke) | Partial | Self-check marks smoke **PASS**; task body still says “CSF pending” |
| **T-B16-4** Slurm: source env; gpuL runs verify before papermill | **PASS** | Yes | `track_a_smoke.sbatch` + train/inference/eval sbatch |
| **T-B16-5** Registry + living docs | **PASS** | Yes | `gate_readiness`, `csf-environment.md`, `execution_log.md` @ `3e90441` |
| **T-B16-6** CSF verification | **Partial** | Yes | Smoke **26419361** COMPLETED; pilot **26419488** SUBMITTED only |
| **IQG** before PIR | **PASS** | Yes (registry `b16_iqg` @ `aa60af4`) | Pilot train explicitly deferred in IQG |
| **M2 / HG-2** | **Not in slice** | Yes (verdict PARTIAL COMPLETE) | Consistent with scope |

**Execution log internal inconsistencies:**

| Field | Stale location | Authoritative |
|---|---|---|
| T-B16-3 status | “PASS (code); **CSF pending**” | Smoke **PASS** @ **26419361**; self-check + verdict |
| T-B16-6 scope | “INCOMPLETE until smoke **+ pilot**” | Smoke criterion met for B16 IQG; pilot is operational follow-up |
| Checkpoint commits | Ends at `ba33483` | Add `3e90441` (smoke registry), `aa60af4` (IQG) for traceability |

---

## 4. Execution Report vs Actual Implementation

| Area | Expected (per mandate/report) | Actual implementation | Recorded? |
|---|---|---|---|
| Env order PYTHONPATH | Repo + MIRAGE `src` first | `track_a_gate_env.sh` and `apply_gate_pythonpath`: **repo-first** | Yes |
| Train argv vs Train.ipynb @ D7 | No legacy interactive-only flags | `build_jupyter_args(train)` omits `--batch_size` / `--no-multi_subject` (**D-B16-1**) | Yes |
| Smoke stop cells | train 0–4; inf/eval 0–2 | `NOTEBOOK_SMOKE_STOP_CELL` matches; nbclient smoke in `verify_runtime.py` | Yes |
| CSF smoke job | COMPLETED exit 0 | Registry `smoke_pass: true`, job **26419361**, commit `ba33483` | Yes |
| GPU sbatch preflight | Fail-fast before gpuL work | train/inference/eval sbatch call `verify-runtime` then step | Yes |
| `smoke` step | Preflight + verify-runtime | `track_a_gate.sh` runs `preflight` then `_verify_runtime` | Yes |
| `materialise` / `gate` sbatch | Mandate focused on TA.2+ gpuL | No `verify-runtime` in those sbatch files (serial/gpu gate script only) | No (implicit) |
| Train/inf/eval gate step verify subject | Subject-aware readiness | `track_a_gate.sh` calls `_verify_runtime "1"` **hardcoded** before papermill for **any** `--subject` | **No** |
| Triple verify on gpuL train | Single pre-gpuL check | sbatch `verify-runtime` + gate `train` runs `_verify_runtime` again (~2×; 3× if counting sbatch + inner) | **No** |
| `export_shell_snippet()` | Parity with shell contract | Snippet lists **MIRAGE-before-repo**; not used at runtime | IQG Low only |
| `gate_run.yaml` `train.batch_size` | Config drives papermill | Key present (`64`); **not** passed in `build_jupyter_args` after D-B16-1 | **No** |
| Registry PIR pointer | Traceability (cf. B15 `b15_post_implementation_review`) | `b16_iqg` present; **no** `b16_post_implementation_review` key yet | **No** |
| `block_gpu_until_smoke` | Gate full chain until smoke | Still `true` after `smoke_pass: true`; note clarifies pilot + authorize | Yes (registry note) |

**Laptop verification (PIR re-run):** `python3 -m pytest tests/unit/test_track_a_gate_env.py` — **7 passed** (matches IQG 4a).

---

## 5. Unrecorded Deviations (Critical)

| Deviation | Impact | Why it matters | Recommended action |
|---|---|---|---|
| **`_verify_runtime "1"`** on train/inference/eval gate steps regardless of `--subject` | Low for argv smoke (structure identical across subjects); argparse smoke always uses subj **1** even on array task for subj 7 | Operators may assume per-subject notebook smoke on gpuL; only papermill args vary by subject | Record in execution log or `csf-environment.md`; optional follow-up to pass `${SUBJECT}` if subject-specific argv regressions are a concern |
| **Redundant `verify-runtime`** (sbatch + inner gate step on gpuL) | Wall-time cost on each gpuL job (~few minutes) | Expected fail-fast layering but not documented | Document as intentional belt-and-suspenders or trim one layer via `execute-implementation-plan` if investigator prefers |
| **T-B16-3 “CSF pending”** with smoke PASS | Documentation drift | Future agents may re-submit smoke unnecessarily | Reconciliation: set T-B16-3 to PASS (CSF smoke **26419361**) |
| **`export_shell_snippet` PYTHONPATH order** | None at runtime (snippet unused) | Copy-paste hazard if someone wires snippet into shell | Reconciliation: align snippet with repo-first or mark “non-authoritative” |
| **`gate_run.yaml` `batch_size` unused** | Confusion only; training batch may come from notebook defaults | D-B16-1 removed flag from argv; yaml still implies configurability | Note in `gate_run.yaml` comment or execution log cross-reference |
| **Missing `b16_post_implementation_review` in registry** | Traceability gap vs B15 pattern | `documentation-reconciliation` / registry pointer after this PIR lands | Add path under `tracks.A` |

---

## 6. Emergent Developments

| Development | Trigger | Current state | Should be documented as |
|---|---|---|---|
| **D-B16-1** train argv fix | Smoke **26419147** argparse failure | **Recorded**; CSF smoke **26419361** PASS | Accepted behaviour (MIRAGE fidelity: no notebook edit) |
| Refactor **B15 monolith** `track_a_papermill.py` → package modules | B16 testability + `python -m` | Shim retains entrypoint; logic in `mirage_ablation/track_a/` | Accepted behaviour |
| **`nbclient` notebook smoke** (not papermill CLI for smoke) | Need stop-at-cell without full notebook run | `verify_runtime.run_notebook_smoke` | Accepted behaviour |
| **`block_gpu_until_smoke: true`** after smoke PASS | Policy: pilot + investigator before full chain | Registry `note` explains; name sounds like smoke still blocking | Accepted behaviour — clarify in ops docs that key means “full chain blocked pending pilot/authorize” or rename in future slice |

---

## 7. Validation Enablement Review

**N/A** — scientific validation / product instrumentation not in scope for B16.

---

## 8. Documentation Reconciliation Actions

| Document | Change needed | Reason |
|---|---|---|
| `docs/implementation_plans/2026-12-13-b16-track-a-gate-readiness-execution-log.md` | Set **T-B16-3** status to PASS including CSF smoke **26419361**; extend **Checkpoint commits** with `3e90441`, `aa60af4`; clarify **T-B16-6** as smoke-complete / pilot-open | Removes stale “CSF pending” vs self-check |
| `runs/registry.yaml` → `tracks.A` | Add `b16_post_implementation_review: post_implementation_reviews/2026-12-13-perception-imagery-latent-ablation-b16-track-a-gate-readiness-review.md` | Parity with `b15_post_implementation_review` |
| `mirage_ablation/track_a/gate_env.py` (`export_shell_snippet`) | Match repo-first PYTHONPATH or document snippet as non-executed | IQG Low finding; prevents misleading copy-paste |
| `configs/track_a/gate_run.yaml` (optional) | Comment that `train.batch_size` is not passed via papermill argv @ D7 (post D-B16-1) | Avoid config/implementation drift |

---

## 9. Risks Introduced by Deviations

| Risk | Source | Likelihood | Impact | Mitigation |
|---|---|---|---|---|
| Full `gpuL` chain submitted before pilot PASS | Ops policy vs `block_gpu_until_smoke` naming | Medium | Wasted GPU hours if train still fails past cell 4 | `execute-experiment` enforces registry policy; record pilot outcome in execution log |
| Subject-specific argv typo undetected on subj 2/5/7 | Hardcoded smoke subj **1** on gpuL inner verify | Low | Late failure on non-1 array tasks | Optional `${SUBJECT}` in `_verify_runtime` call |
| Operator trusts `export_shell_snippet` | Wrong PYTHONPATH order in doc helper | Low | Import errors if pasted into shell | Reconciliation §8 |
| Stale B16 log blocks re-gate | T-B16-3 “CSF pending” | Medium | Duplicate smoke jobs | Reconciliation §8 |

---

## 10. Suitability for Future Changes

- **Is the current documentation sufficient for safe modification?** **Mostly yes** for the preventative gate contract (env shell, smoke sbatch, registry flags). **Gaps:** execution log task statuses vs smoke PASS; hardcoded verify subject; meaning of `block_gpu_until_smoke` after `smoke_pass`.
- **Missing for safe ops:** Pilot train outcome line in CSF evidence table; explicit “do not clear `block_gpu_until_smoke` until investigator authorizes full chain” in one authoritative table (partially in registry `note` only).
- **New design/plan required?** **No** for B16 scope. **Yes** (existing execution plan) for full **S12** / **M2** — route **`execute-experiment`**, not a new B16 plan.

---

## 11. Final Assessment

- **Implementation matches documented reality (B16 code slice):** **Yes**, with unrecorded nuance on verify subject id and redundant verify calls.
- **All deviations now recorded:** **No** — six items in §5 need log or living-doc capture via reconciliation.
- **Documentation fit for future work:** **Yes** after minimal §8 updates; IQG + registry `gate_readiness` are authoritative for smoke-gated submit policy.

**B16 slice verdict (implementation):** **COMPLETE** for mandated preventative gate hardening @ IQG **PASS** (smoke **26419361**).  
**B16 slice verdict (operations):** **PARTIAL COMPLETE** — pilot train **26419488** and full TA.2–TA.5 chain remain **out of slice**; consistent with execution log.

### Required Follow-Up Actions

1. **`documentation-reconciliation`** — apply §8 (execution log freshness, optional `gate_run.yaml` / `export_shell_snippet`, registry PIR pointer).
2. **`execute-experiment`** — after pilot train **26419488** (or successor) **COMPLETED** exit 0, append outcome to B16 execution log; investigator authorizes full `gpuL` chain per registry `note`.
3. **Do not** treat B16 PIR as **M2** / **HG-2** — full S12 gate remains downstream.