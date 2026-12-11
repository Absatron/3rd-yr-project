# Post-Implementation Review: B8 Track A vendoring (scaffold + IQG remediation)

**Date:** 2026-12-11  
**Reviewer:** AI-assisted (post-implementation-review subagent)  
**Scope:** **B8 only** — execution-plan Track A **TA.1 scaffold** (notebook vendoring, `paths.yaml`, `verify-env`, env/sbatch scaffold); ad-hoc IQG remediations (`e901de5` → `28bbecc`; living-doc chain `8664f1f`, `d1370a8`, `f368bd3` on laptop `HEAD` **@ review**). **Not** CSF env creation, post-freeze `track_a.lock` commit, full **TA.1** PASS, or **TA.2–TA.5** / **M2** / **HG-2**.  
**Problem definition equivalent:** [docs/workflow_stages/pipeline_definitions/2026-09-06-perception-imagery-latent-ablation-pipeline-definition.md](../docs/workflow_stages/pipeline_definitions/2026-09-06-perception-imagery-latent-ablation-pipeline-definition.md) (S12 reproduction gate boundary)  
**Solution design:** [docs/workflow_stages/model_designs/2026-09-06-perception-imagery-latent-ablation-option-3.md](../docs/workflow_stages/model_designs/2026-09-06-perception-imagery-latent-ablation-option-3.md) (Track A authoritative path, dual-track gating)  
**Implementation authority:** [docs/workflow_stages/execution_plans/2026-09-10-perception-imagery-latent-ablation-execution-plan.md](../docs/workflow_stages/execution_plans/2026-09-10-perception-imagery-latent-ablation-execution-plan.md) § Track A TA.1–TA.5; study execution log item **B8** (resolved 2026-12-11)  
**Execution report:** [docs/implementation_plans/2026-12-11-b8-track-a-vendoring-execution-log.md](../docs/implementation_plans/2026-12-11-b8-track-a-vendoring-execution-log.md) (T-B8-1–T-B8-5; § Ad-hoc IQG remediation)  
**Mirror log:** [implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-execution-log.md](../implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-execution-log.md) § B8  
**Quality gates:** Initial **FAIL** [docs/quality_gates/2026-12-11-b8-track-a-vendoring-implementation-quality-gate.md](../docs/quality_gates/2026-12-11-b8-track-a-vendoring-implementation-quality-gate.md) (`a86fbd3..e901de5`, 4b High ×2); authoritative **PASS** [docs/quality_gates/2026-12-11-b8-track-a-vendoring-implementation-quality-gate-rerun.md](../docs/quality_gates/2026-12-11-b8-track-a-vendoring-implementation-quality-gate-rerun.md) (`e901de5..28bbecc`; doc stamps through `8664f1f` / workspace `d1370a8`)  
**Registry:** `runs/registry.yaml` → `tracks.A`, `tracks.A.b8_iqg`, `milestones.M2_track_a_gate_pass`, `provenance.mirage_notebook_commit`  
**Git reviewed:** scaffold `e901de5b32267a61b0277643c4eeb3d956aef050`; remediation `28bbeccc11fe637036ea0dd8d78b97b93c74008a`; registry/doc pointer `8664f1fb28bf3e252019b5c2da654d0a1c80f837`; laptop workspace `git rev-parse HEAD` → `d1370a8` (includes IQG PASS registry lines post-`8664f1f`)

---

## 1. Review Scope & Method

- **Implementation version:** Three-code commits `a86fbd3..28bbecc` plus documentation commits documenting IQG PASS (`8664f1f`, `d1370a8`, `f368bd3`). Science checkpoint for vendoring scaffold: **`e901de5`**; integrity fixes: **`28bbecc`**.
- **Artifacts examined:** `track_a/{Train,recon_inference_mi,final_evaluations_multi_mi}.ipynb`, `VENDORED.json`, `README.md`; `configs/track_a/paths.yaml`; `configs/environments/track_a.lock` (pre-freeze); `requirements-track-a*.txt`; `scripts/track_a_gate.sh`, `scripts/track_a_lock_verify.py`; `scripts/csf/create_track_a_env.sbatch`; `tests/unit/test_track_a_lock_verify.py`; `runs/track_a_gate/verify-env-*.log`; `runs/registry.yaml`; `runs/execution_log.md`; study + ingest execution log § B8; both IQG reports; `docs/CSF/csf-environment.md` Track A section.
- **Out of scope:** CSF Slurm `create_track_a_env` job (not submitted); post-freeze lock bytes on `origin/main`; `runs/track_a_gate/verify_env_latest.json` (only emitted on full `verify-env` PASS); notebook execution (**TA.2+**); `evaluation.reproduction_gate` (**TA.5**); scratch `mirage_dataset` materialisation.
- **Comparison approach:** B8 execution-log acceptance vs on-disk tree vs IQG 4a–4c; TA.1 exec-plan wording vs scaffold behaviour; classify recorded vs unrecorded deviations; M2 blocker state vs delivered scaffold.

---

## 2. Summary of Findings

| Category | Count |
|---|---|
| Recorded deviations (B8 execution log, registry, IQG, runs/execution_log.md) | 5 operative (+ 2 intentional deferrals) |
| Unrecorded deviations (found in this review) | 7 |
| Emergent developments | 5 |
| Documentation gaps | 8 |

---

## 3. Plan vs Execution Report

| Planned item (B8 / TA.1 scaffold) | Execution outcome | Recorded in log? | Notes |
|---|---|---|---|
| **T-B8-1** Vendor three notebooks @ D7 `7dbc13f`, byte-identical | **As planned / PASS** | Yes | `VENDORED.json` sha256; IQG 4a notebook loop **PASS** |
| **T-B8-2** `configs/track_a/paths.yaml` | **As planned / PASS** | Yes | Scratch roots + manifest hashes align registry `csf.scratch_root_absolute` / `provenance.manifest_sha256` |
| **T-B8-3** `track_a_gate.sh --step verify-env` | **As planned / PASS** (laptop) | Yes | Exit **2** `MISSING_ENV`; pre-env checks OK (PIR re-run 2026-12-11) |
| **T-B8-4** Env scaffold (`requirements-track-a*`, sbatch, pre-freeze lock) | **Different then remediated / PASS** | Partially | Initial scaffold **FAIL** IQG 4b High ×2 @ `e901de5`; fixed @ `28bbecc` per ad-hoc log |
| **T-B8-5** Living docs | **As planned / PASS** | Yes | Registry `tracks.A`, study log B8 resolved, `csf-environment.md` |
| **B8 system acceptance** — no TA.2–TA.5 | **As planned / PASS** | Yes | Gate script rejects non–`verify-env` steps |
| **B8 system acceptance** — registry B8 blocker cleared | **As planned / PASS** | Yes | Study log ~~B8~~ resolved; `tracks.A.status: vendored_scaffold` |
| **TA.1 full acceptance** (exec plan) | **Deferred** (out of B8 slice) | Yes | IQG + B8 log: CSF env + post-freeze lock + GPU `verify-env` |
| **IQG** before PIR | **FAIL** then **PASS** | Yes | `tracks.A.b8_iqg.overall_verdict: PASS`; `runs/execution_log.md` lines 547–549 |

**Execution log internal inconsistencies (claims vs authoritative registry / gates):**

| Field | Stale location | Authoritative |
|---|---|---|
| B8 checkpoint / verdict header | [docs/implementation_plans/2026-12-11-b8-track-a-vendoring-execution-log.md](../docs/implementation_plans/2026-12-11-b8-track-a-vendoring-execution-log.md) header: `checkpoint_commit: e901de5`; **COMPLETE (scaffold)** only | Registry `b8_iqg.remediation_commit: 28bbecc`, `overall_verdict: PASS`; ad-hoc § documents remediation |
| B8 “next step” | Ingest execution log § B8: **`implementation-quality-gate`** | IQG re-gate **PASS**; next is CSF sbatch + TA.1 (study log + `runs/execution_log.md` 549) |
| IQG registry hygiene | IQG rerun § “blockers still list 4b High strings” | `tracks.A.b8_iqg.blockers: []` @ registry read in PIR (updated `8664f1f` / `d1370a8`) |

---

## 4. Execution Report vs Actual Implementation

| Area | Expected (per plan/report) | Actual implementation | Recorded? |
|---|---|---|---|
| Notebook logic unchanged | Track A fidelity | Vendored copies only; `track_a/README.md` states no cell edits | Yes |
| `mirage_fork_commit` gate | TA.1 + vendoring | `track_a_gate.sh` + sbatch check vs `VENDORED.json` / submodule | Yes |
| Env location | Exec plan table `envs/track_a` | Scratch `${SCRATCH}/envs/track_a` in sbatch + `paths.yaml` `track_a_env` | Yes (dual-root pattern) |
| Pre-freeze lock | Comment pins until CSF freeze | `track_a.lock` comment matrix only | Yes |
| Post-freeze lock enforcement | TA.1 all packages match lock | `track_a_lock_verify.py` modes `comment_pins` / `frozen` / `empty` → fail on `empty` | Yes (post-`28bbecc`) |
| pip install order | MIRAGE `setup.sh` torch before xformers | GPU file first in sbatch; `xformers` only in GPU reqs after pinned torch | Yes (post-`28bbecc`) |
| CLIP VCS pin | IQG recommended | Pinned `@a1d0717…` in `requirements-track-a-gpu.txt` | Yes |
| `verify-env` without env | Clear failure, not false PASS | Exit **2** before lock/import/GPU; no `verify_env_latest.json` | Yes |
| TA.2+ driver steps | Exec plan notebooks | `track_a_gate.sh` exits **2** for non–`verify-env` | Yes (B8 boundary) |
| Lock parity direction | Full TA.1 integrity | Post-freeze: lock ⊆ env only; extra env packages not flagged | IQG rerun residual only |
| `verify_env_latest.json` metadata | Audit trail | No `lock_mode` field when written | IQG rerun residual only |
| Unpinned `xformers` / 2× `git+` deps | MIRAGE parity | Still floating on GPU install path | IQG rerun (optional hygiene) |
| `create_track_a_env.sbatch` `git pull` | Reproducibility | `--ff-only` without manifest backup (cf. IP-4 `s3_targets` pattern) | **No** |
| CSF env job | Post-B8 ops | **Not submitted** | Yes |
| `study.b8_pir` / `tracks.A.post_implementation_review` | Traceability (IP-4/IP-5 pattern) | Absent in registry | **No** |
| `study.b8_git_commits` list | Traceability (cf. `ip5_git_commits`) | Only under `tracks.A.b8_iqg` scaffold/remediation SHAs | Partial |

---

## 5. Unrecorded Deviations (Critical)

| Deviation | Impact | Why it matters | Recommended action |
|---|---|---|---|
| B8 dedicated execution log header frozen @ `e901de5` | Agents may think IQG remediation out of scope | Remediation is part of delivered B8 integrity path | Update header: `remediation_commit`, IQG PASS, PIR path |
| Ingest execution log § B8 “Next: IQG” | Wrong sequencing after PASS | Mirrors stale pre-gate state | Point to CSF env + TA.1; cite IQG PASS + PIR |
| No `study.b8_pir` / `tracks.A.post_implementation_review` | Weaker audit chain vs IP-5 | Registry is source of truth for agent routing | Add pointer after this PIR lands |
| No `study.b8_git_commits` array | Harder to diff B8 slice | Optional but consistent with IP-5 | Add `[e901de5, 28bbecc]` (+ doc SHAs if desired) |
| IQG initial FAIL causes absent from B8 log § Summary | Audit gap | Only ad-hoc § records FAIL | One-line FAIL → PASS in § Summary |
| `create_track_a_env.sbatch` bare `git pull` | Manifest clobber risk on CSF | Same class as IP-5 IQG Medium | Document or port manifest backup pattern before long TA runs |
| Residual lock verifier one-way check | Weaker than full bidirectional freeze diff | Documented in IQG rerun, not execution log | Optional follow-up before TA.1 sign-off on CSF |

---

## 6. Emergent Developments

| Development | Trigger | Current state | Should be documented as |
|---|---|---|---|
| IQG **FAIL** @ `e901de5` (lock bypass + pip order) | B8 4b adversarial review | **Fixed** @ `28bbecc`; re-gate **PASS** | Accepted remediation (ad-hoc log + IQG rerun) |
| New module `track_a_lock_verify.py` + unit tests | High #1 fix | **3 passed** laptop (PIR verify) | Accepted TA.1 enforcement mechanism |
| Dedicated B8 execution log under `docs/implementation_plans/` | Operational slice not in IP-6 | Authoritative for B8 | Accepted; reconcile header with IQG PASS |
| `8664f1f` → `d1370a8` doc-only commits | Registry IQG PASS narration | On `origin/main` ahead of `28bbecc` code | Accepted living-doc updates |
| Open dependency hygiene (unpinned xformers, 2× git HEAD) | 4c pre-remediation / rerun residual | Unchanged in remediation diff | **Follow-up** optional before M2 stress runs |

---

## 7. Validation Enablement Review

**N/A** — scientific reproduction scaffold; no product validation strategy in scope.

---

## 8. Documentation Reconciliation Actions

| Document | Change needed | Reason |
|---|---|---|
| `docs/implementation_plans/2026-12-11-b8-track-a-vendoring-execution-log.md` | Extend header: `remediation_commit: 28bbecc`, IQG **PASS**, `post_implementation_review: <this file>`; § Summary FAIL→PASS | Header still scaffold-only @ `e901de5` |
| `implementation_plans/…-s1-s4-ingest-execution-log.md` § B8 | Replace “Next: IQG” with IQG PASS + CSF TA.1 + PIR path | Stale next step |
| `runs/registry.yaml` → `study` | Add `b8_pir` (and optional `b8_git_commits`) | Parity with `ip5_pir` |
| `runs/registry.yaml` → `tracks.A` | Add `post_implementation_review: <this file>`; optional `b8_scaffold_checkpoint` / `b8_remediation_checkpoint` keys if consolidating `b8_iqg` | Agent traceability |
| `runs/registry.yaml` → `tracks.A.b8_iqg` | Confirm `blockers: []` narrative matches rerun gate footnote | Hygiene already applied; cross-link PIR |
| `docs/CSF/csf-environment.md` | After first env job: record Slurm job id + freeze commit SHA | AGENTS living-doc rule when CSF work runs |
| `docs/quality_gates/…-implementation-quality-gate-rerun.md` | Footnote that registry `blockers` cleared in `8664f1f`/`d1370a8` if readers use stale PDF | Avoid misread of § registry hygiene |
| Study execution log header | Add PIR path when reconciliation runs | Currently lists next ops only |

---

## 9. Risks Introduced by Deviations

| Risk | Source | Likelihood | Impact | Mitigation |
|---|---|---|---|---|
| Agents skip IQG remediation narrative | Stale B8 log header @ `e901de5` only | Medium | Medium (false “pre-remediation” codebase) | Reconciliation §8 |
| CSF pip resolver failure on unpinned xformers | Floating GPU dep | Medium | High (blocked M2) | Monitor Slurm log; pin after first green freeze |
| `git pull` overwrites home `model_weights_manifest.json` during env job | sbatch pull without backup | Low | Medium | Manifest backup pattern before TA.2+ |
| False confidence on TA.1 from laptop exit **2** | MISSING_ENV is success for B8 only | Low | Medium if misread as TA.1 PASS | Registry M2 remains **blocked**; exec plan wording |
| One-way lock ⊆ env check | Extra packages in env undetected | Low | Low–Medium at M2 | Optional bidirectional check on CSF freeze |

---

## 10. Suitability for Future Changes

- **Is the current documentation sufficient for safe modification?** **Partially** — registry `tracks.A` + IQG PASS are authoritative for integrity fixes; B8 dedicated log header and ingest § B8 next-step lag IQG closure; no `b8_pir` pointer yet.
- **If no, what is missing?** Closed B8 narrative (scaffold + remediation + IQG); PIR/registry cross-links; optional CSF job id when env is created.
- **Does the system diverge enough to require a new design or plan?** **No** — B8 is an operational slice of the approved execution plan; deferrals (TA.1 full, TA.2–TA.5) are explicit and correct.

---

## 11. Final Assessment

| Criterion | Verdict |
|---|---|
| Implementation matches documented B8 scope (vendoring + verify-env scaffold + env bootstrap scripts) | **Yes** @ `28bbecc` code (+ doc commits on main) |
| IQG mandatory findings closed | **Yes** — re-gate **PASS**; High ×2 remediated |
| TA.1 / M2 / HG-2 satisfied | **No** — **expected**; M2 `blocked` on env + TA.2–TA.5 |
| All deviations recorded | **No** — seven items §5; IQG residuals partly gate-only |
| Documentation fit for CSF TA.1 kickoff | **Yes** after light §8 reconciliation |

### Adjudication — investigator / IQG context

| Item | Disposition | Rationale |
|---|---|---|
| IQG 4b High ×2 @ `e901de5` | **Fixed** @ `28bbecc` | Lock verifier + sbatch/requirements order |
| Laptop `verify-env` exit **2** | **Accepted** | B8 acceptance criterion |
| No CSF `create_track_a_env` in B8 turn | **Accepted** | Documented deferral; IQG PASS does not claim TA.1 |
| TA.2+ not in `track_a_gate.sh` | **Accepted** | B8 boundary; route `execute-experiment` later |
| Unpinned xformers / git deps | **Deferred hygiene** | IQG rerun non-blocking |
| Residual one-way lock check | **Deferred hardening** | Documented in IQG rerun |

### Overall verdict

**Acceptable with reconciliation** — B8 delivers MIRAGE notebook vendoring @ D7, path contract to Track B S1–S4 scratch outputs, and a TA.1 bootstrap path whose mandatory IQG **High** findings are fixed on `main`. **M2** remains correctly **blocked** until CSF env, post-freeze lock commit, and full **TA.1** `verify-env` **PASS**. Living docs should close the scaffold-only execution-log header and add registry PIR pointers (§8).

### Required follow-up actions

1. Route **`documentation-reconciliation`** with this review path; apply §8 (priority: B8 execution log header, ingest § B8, `study.b8_pir` / `tracks.A.post_implementation_review`).
2. Route **`execute-implementation-plan`** (or CSF ops per `AGENTS.md`): `sbatch scripts/csf/create_track_a_env.sbatch` → commit frozen `track_a.lock` → CSF `verify-env` **PASS** → **`execute-experiment`** **TA.2–TA.5** for **M2** / **HG-2**.
3. Optional hardening before heavy GPU work: pin `xformers` after first successful CSF freeze; manifest backup on track-a sbatch `git pull`.

---

## Appendix — Acceptance spot-check

| Criterion | Evidence |
|---|---|
| Three notebooks vendored | `track_a/*.ipynb`; `VENDORED.json` |
| sha256 stable | IQG 4a + PIR `verify-env` OK line |
| `paths.yaml` manifest hash | `4c6f3f8ea8db…` matches `provenance.manifest_sha256` |
| `verify-env` missing env | Exit **2**; log `runs/track_a_gate/verify-env-20261211T180556Z.log` |
| Lock unit tests | **3 passed** (`test_track_a_lock_verify.py`) |
| IQG scaffold | Initial **FAIL** `e901de5`; rerun **PASS** `28bbecc` |
| Registry B8 IQG | `tracks.A.b8_iqg.overall_verdict: PASS 2026-12-11` |
| M2 milestone | `status: blocked`; `b8_vendoring_complete_at: 2026-12-11` |
| TA.1 full / M2 sign-off | **Not met** — intentional |