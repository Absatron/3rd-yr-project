# Post-Implementation Review: IP-4 Phase 3 S3 Targets (T-030–T-036)

**Date:** 2026-12-10  
**Reviewer:** AI-assisted (post-implementation-review subagent)  
**Scope:** **IP-4 Phase 3 only** — tasks T-030 through T-036 (S3 frozen-encoder targets); **T-031 production** assessed via prerequisite **T-031-M1** (separate PIR), not re-audited here  
**Problem definition equivalent:** Track B ingest / shared S1–S4 scope in `docs/workflow_stages/pipeline_definitions/` (referenced by implementation plan); frozen encoders and MIRAGE numerics per plan §3 (R5, R6) and HC-02, HC-08  
**Solution design:** [docs/workflow_stages/model_designs/2026-09-06-perception-imagery-latent-ablation-option-3.md](../docs/workflow_stages/model_designs/2026-09-06-perception-imagery-latent-ablation-option-3.md) (Track B modular package; shared frozen weights and targets for S5+)  
**Implementation plan:** [implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-implementation-plan.md](../implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-implementation-plan.md) § Phase 3 (T-030–T-036), §5.3 S3 data contract  
**Execution report:** [implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-execution-log.md](../implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-execution-log.md) § IP-4 slice boundary, § 2026-12-10 IP-4 S3 CSF continuation; supplementary narrative in [docs/implementation_plans/…-execution-log.md](../docs/implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-execution-log.md) § IP-4 S3 CSF / T-036 remediation (mirror — see §5)  
**Quality gate:** [docs/quality_gates/2026-12-10-ip4-s3-targets-implementation-quality-gate.md](../docs/quality_gates/2026-12-10-ip4-s3-targets-implementation-quality-gate.md) (**PASS**)  
**Investigation (T-036 failures):** [docs/analysis/2026-12-10-t036-s3-production-failures-investigation.md](../docs/analysis/2026-12-10-t036-s3-production-failures-investigation.md)  
**Registry:** `runs/registry.yaml` → `pipeline_order.IP-4_S3_targets`, `ip4_s3_*` job records, `provenance.mirage_fork_commit` / `stablecascade_commit`  
**Git reviewed:** feature baseline **`500d7f2`** (slice commit: `mirage_compat`, targets CLI, D7 submodules) → checkpoint **`ebecb34`** (resume finalize short-circuit); remediation commits in range `876d9d9`–`ebecb34`; docs-only on `main`: `d85fd98`, `9d475d7` (outside code checkpoint per IQG)

---

## 1. Review Scope & Method

- **Implementation version:** Commits `500d7f2913d1ffd3a4c2c9c388cf288753cd88c2` (baseline) through `ebecb34` (T-036 OOM finalize fix); seven commits in `500d7f2..ebecb34` per IQG.
- **Artifacts examined:** `third_party/MIRAGE`, `third_party/StableCascade`; `mirage_ablation/mirage_compat/embedders.py`; `mirage_ablation/targets/{index,cli,writer,store,heads}.py`; `mirage_ablation/provenance.py`; `scripts/csf/{s3_targets.sbatch,setup_s3_submodules.sh}`; `tests/unit/test_{target_index,s3_targets_cli,head_shapes,mirage_compat_contract,provenance}.py`; `tests/integration/test_embedders_gpu.py`; `runs/registry.yaml`; `runs/execution_log.md`; implementation execution log (canonical + `docs/implementation_plans/` mirror); study execution log § IP-4; IQG report; T-036 RCA; git history.
- **Out of scope:** CSF scratch byte-level audit of four `.h5` files and `targets_meta.json` (claims taken from execution log, registry, IQG optional SSH head listing); T-031-M1 HF download slice (separate milestone); IP-5 / S4.
- **Comparison approach:** Plan acceptance criteria and Option 3 / §5.3 contract vs execution log vs on-disk code/tests; adjudicate investigator-listed deviations; classify recorded vs unrecorded; cross-check IQG 4a–4c open items against `HEAD` code at `ebecb34` (+ laptop `9d475d7` for pytest count only).

---

## 2. Summary of Findings

| Category | Count |
|---|---|
| Recorded deviations (execution log continuation, registry `ip4_s3_*`, RCA, mirror § deviations) | 8 operative |
| Unrecorded deviations (found in this review) | 9 |
| Emergent developments | 7 |
| Documentation gaps | 8 |

---

## 3. Plan vs Execution Report

| Planned item | Execution outcome | Recorded in log? | Notes |
|---|---|---|---|
| **T-030** Pin MIRAGE + Stable Cascade submodules; registry SHAs | **As planned / PASS** | Yes | D7 in registry; `setup_s3_submodules.sh` symlinks Stable Cascade into MIRAGE `src/` (helper not named in plan text). |
| **T-031** Frozen S3 inputs + manifest hashes | **Prerequisite / PASS** (T-031-M1) | Yes (separate §) | IP-4 registry `depends_on: T-031-M1`; plan T-031 checkboxes marked complete from M1 closeout. Not re-executed inside IP-4 slice. |
| **T-032** `mirage_compat` embedders + GPU integration | **Different / PASS** | Yes | CSF **26276444**; **`876d9d9`** float32 L2 norm on retrieval (`dim=2`) vs upstream bfloat16 path; VDVAE `torch.manual_seed(42)` per image (C10). Determinism probed in GPU test + optional production flag. |
| **T-033** Train-only index + D4 audited exceptions | **As planned / PASS** | Yes | Real data **N=69566**; **6** imagery exceptions in meta (4 test-subject audited + tuning overlaps per plan narrative). |
| **T-034** S3 CLI, HDF5 writers, `--resume`, `targets_meta.json` | **Different / PASS** | Yes | **`ebecb34`** adds **finalize-only** path when `rows_done==N` (not explicit in plan resume wording). Unit test `test_s3_resume_finalize_skips_embedder` added in checkpoint range. |
| **T-035** `HEAD_SPECS` + `test_head_shapes.py` | **As planned / PASS** | Yes | Laptop/CSF via `tests/unit` bundle. |
| **T-036** `s3_targets.sbatch`, **4×** array **COMPLETED 0:0**, T-034 real-data | **Different / PASS** (operational) | Partially | **Not** a single green array: **26276516** fail; **26277909** UTF-8 fail; **26278489** 3/4 + task 2 OOM; **26281895** closes retrieval. Aggregate outcome matches T-034 acceptance per log + registry. |
| **CSF** `gpuL`, `HF_HUB_OFFLINE=1`, `--resume` | **As planned** (+ extras) | Partially | Sbatch adds **`--determinism-probe`** (not in T-036 plan text); git stash/checkout/pull pattern (**`0784c15`**). |

**Execution log internal inconsistencies (authoritative vs stale):**

| Field | Stale location | Authoritative (IQG + registry + §718) |
|---|---|---|
| `baseline_sha` | § Slice boundary table: `33c02d5` | **`500d7f2`** |
| `checkpoint_commit` | Same table: **`500d7f2`** only | **`ebecb34`** |
| IQG status | §718 “recommend implementation-quality-gate” | IQG **PASS** 2026-12-10 (report on disk) |
| pytest count | §703 “52 passed” | IQG: **54 passed, 1 skipped** at `9d475d7` (+2 tests in slice after `ebecb34`) |

---

## 4. Execution Report vs Actual Implementation

| Area | Expected (per plan/report) | Actual implementation | Recorded? |
|---|---|---|---|
| S3 layout §5.3 | Four heads + `index.parquet` + `targets_meta.json` | Code writes `image_cls.h5`, `text.h5`, `retrieval_hidden.h5`, `vdvae.h5`; meta merges per-head sha256 | Yes (claims) |
| Embedder contract R5 | Shapes 768, 77×1280, 257×1024 L2, 91168 | `HEAD_SPECS` + `embedders.py` match; retrieval normalized in float32 | Yes |
| Upstream unmodified | No edits in `third_party/*` | Submodules present; `MirageEmbedders` imports upstream classes | Yes |
| `provenance.py` registry read | T-003 run records | **`13984e3`:** `read_text(encoding="utf-8")`; `test_load_registry_utf8_under_ascii_locale` | Yes (RCA + IQG) |
| `s3_targets.sbatch` | Plan: pull, offline HF, `--resume` | Stash manifest, checkout dirty paths, `pull --ff-only` warn-continue, submodule + `setup_s3_submodules.sh`, **`--determinism-probe`** | Partially |
| Resume semantics T-034 | Continue encoding after kill; identical to uninterrupted run | Writer batch resume unchanged; **new** `finalize_complete_head` skips embedder when complete | Yes (`ebecb34`); plan text silent |
| T-032 acceptance | No `requires_grad` | `_assert_frozen` in embedders | Yes (unit contract) |
| GPU env | `track_b.lock` / create env | Registry: manual pip / numpy-onnx on CSF **26275146** beyond lock | Yes (registry + mirror deviations) |
| Canonical vs mirror execution log | Single source of truth | **`implementation_plans/…-execution-log.md`** lacks § IP-4 S3 CSF table and T-036 step-by-step remediation present in **`docs/implementation_plans/`** mirror | **No** |
| IQG 4b High | Stash-pop manifest risk | Still **`git stash pop`** with warn-continue on failure (`s3_targets.sbatch` L45–48) | Yes (IQG open) |
| IQG 4b Info | `finalize_complete_head` trusts `rows_done` only | No shape/dataset cross-check in code | Partially (IQG only) |

---

## 5. Unrecorded Deviations (Critical)

| Deviation | Impact | Why it matters | Recommended action |
|---|---|---|---|
| **Canonical execution log missing IP-4 remediation sections** | Medium | Agents reading only `implementation_plans/…-execution-log.md` miss UTF-8 / OOM / scp narrative captured in `docs/implementation_plans/` mirror | Merge mirror §§ 656–698 into canonical log (or drop mirror after merge); reconciliation per AGENTS living-doc rule |
| **Slice boundary table** still `33c02d5` / checkpoint `500d7f2` | Medium | Conflicts with registry `baseline_sha: 500d7f2`, `checkpoint_commit: ebecb34` and IQG diff range | Update § Slice boundary IP-4 fields; add `files_touched` / commit list `500d7f2..ebecb34` |
| **`--determinism-probe` on every T-036 production run** | Medium (ops) | Loads full `MirageEmbedders` + double encode on first row; contributed to **~83GB RSS** OOM on resume when encode already complete (registry note) | Document in plan T-036 / CSF doc: production vs smoke; consider dropping flag on resume or after T-032 gate |
| **No IP-4 Deviations Register** (cf. IP-3) | Low–medium | scp hotfix, login-node-style home reconcile, split finalize job, GPU env drift scattered across registry + mirror | Add IP-4 deviations table to execution log |
| **§ Ad-hoc changes (pilot)** has no IP-4 entry | Low | Skill expects pilot deviations there; T-036 failure chain only in dated sections / RCA | Optional ad-hoc block linking RCA + job IDs |
| **T-036 plan checkbox “4 tasks one array”** vs split jobs | Low (classification) | Scientific acceptance met; wording strictness | Record as **operational deviation accepted**: primary array + `--array=2` finalize |
| **Docs commits `d85fd98`, `9d475d7` outside `ebecb34`** | Low | Laptop pytest count / log hygiene ahead of checkpoint | Note in slice boundary: docs-only post-checkpoint or fold into next reconciliation |
| **H5 `git_commit` attrs may differ by job** (`13984e3` encode vs `ebecb34` finalize) | Low (provenance) | HG / reproducibility audits may see mixed short hashes on one production wave | Log per-head attr SHA from scratch or accept mixed with registry job→commit map |
| **IQG §718 still recommends IQG** | Low | Stale vs completed gate | Supersede with link to PASS report |

---

## 6. Emergent Developments

| Development | Trigger | Current State | Should be documented as |
|---|---|---|---|
| **`finalize_complete_head` / `finalize_only` CLI path** | Task 2 OOM on resume after full encode (**26278489**) | Shipped **`ebecb34`**; tested in `test_s3_resume_finalize_skips_embedder` | **Accepted behaviour** for resume/finalize; amend T-034 acceptance text (finalize without re-encode when complete) |
| **`s3_targets.sbatch` git stash / checkout discipline** | **26276516** dirty home + `git pull` under `set -e` | Pattern in **`0784c15`**; precedents S1/S2 sbatch | **Accepted operational procedure** with **follow-up**: IQG High manifest backup/restore |
| **UTF-8 explicit registry I/O** | **26277909** post-encode failure | **`13984e3`** + C-locale unit test | **Accepted fix**; add IQG 4a C-locale check to standard ingest gates |
| **`setup_s3_submodules.sh`** | MIRAGE expects `src/StableCascade` layout (C7/R6) | Symlink helper run from sbatch | **Accepted** implementation detail for T-030 |
| **CSF GPU env manual packages** | Stable Cascade import failures on **26275146** | Scratch env patched; `requirements-track-b-gpu.txt` updated on laptop in **`876d9d9`** | **Technical debt** until green `create_track_b_env` + recommitted `track_b.lock` on CSF |
| **scp hotfix before `876d9d9` push** | T-032 norm fix needed before T-036 | Documented registry + mirror | **Accepted ops** (same class as IP-3 scp); prefer push-then-pull |
| **RCA “defer IQG” section** | Written mid-incident | Superseded by IQG PASS | **Historical** — mark RCA status note pointing to IQG/PIR |

---

## 7. Validation Enablement Review

**N/A** — scientific data-prep milestone; no product validation strategy in scope.

---

## 8. Documentation Reconciliation Actions

| Document | Change needed | Reason |
|---|---|---|
| `implementation_plans/2026-10-27-…-s1-s4-ingest-execution-log.md` | Merge content from `docs/implementation_plans/…-execution-log.md` §§ IP-4 S3 CSF, T-036 remediation chains; update § Slice boundary IP-4: `baseline_sha` → **`500d7f2`**, `checkpoint_commit` → **`ebecb34`**; refresh pytest count; mark IQG **PASS** with link; add **IP-4 Deviations Register** | Canonical log is behind mirror; stale SHAs and gate recommendation |
| `docs/implementation_plans/…-execution-log.md` | After merge: either delete duplicate IP-4 sections or add banner “mirror of canonical — do not edit” | Prevent dual sources of truth |
| `runs/execution_log.md` | Ensure IP-4 closeout paragraph cites **`ebecb34`**, job **26281895**, and optional ops follow-ups (manifest hardening, GPU lock) | Already detailed; align with reconciled implementation log |
| `runs/registry.yaml` | Optional: `ip4_git_commits: [500d7f2, …, ebecb34]`; `package_status` line for S3 targets complete; track open **sbatch manifest hardening** task id | Single provenance chain for IP-5 entry |
| `implementation_plans/…-s1-s4-ingest-implementation-plan.md` | T-034/T-036: document **finalize when `rows_done==N`**, optional **`--determinism-probe`** policy on production sbatch; T-036 acceptance note allowing **split finalize** job | Plan text vs shipped behaviour |
| `docs/CSF/csf-environment.md` | § **T-036 / s3_targets.sbatch**: env vars, array→head map, home-clone stash procedure, **`sbatch --array=2`** finalize pattern, corrupt partial HDF5 recovery (RCA/registry UTF-8 run vdvae note) | Operators running IP-5 or re-encode |
| `docs/quality_gates/2026-12-10-ip4-s3-targets-implementation-quality-gate.md` | Note reconciliation of execution log slice table after doc merge; keep **4b High** open until sbatch fix lands | IQG already flags log hygiene |
| `docs/workflow_stages/execution_plans/2026-09-10-…-execution-log.md` | Add IQG PASS + PIR link when reconciliation completes | Living study log milestone |
| `AGENTS.md` / CSF rules | Cross-link S3 production home-clone procedure if not already in csf-environment | Reduce repeat **26276516** class failures |

**Route sbatch manifest hardening (IQG 4b High)** to **`execute-implementation-plan`** as a small ops task — IQG marks non-blocking for IP-4 acceptance.

---

## 9. Risks Introduced by Deviations

| Risk | Source | Likelihood | Impact | Mitigation |
|---|---|---|---|---|
| **HG-0 manifest stub on CSF home** after failed `stash pop` | `s3_targets.sbatch` | Low–medium | Wrong hash gate / training block | Implement scratch/tmp manifest backup per IQG; verify before next GPU array |
| **Stale code on GPU node** if `git pull` fails | warn-continue pull | Medium | Wrong embedder or CLI on encode | Fail-closed option or preflight `git rev-parse` vs expected SHA in sbatch |
| **`rows_done` spoof / corrupt HDF5** without shape check | `finalize_complete_head` | Low | Bad targets downstream | Optional attrs shape check; manual audit spot-check N and norms |
| **OOM on any future full re-run with `--determinism-probe`** | Production sbatch flag | Medium | Lost GPU hours | Drop probe on production or run probe once in T-032 only |
| **Scratch env ≠ committed lock** | Manual GPU installs | Medium | Non-reproducible embedder env | Re-run `create_track_b_env` with `INSTALL_GPU=1`; commit freeze |
| **Mixed `git_commit` on S3 H5 attrs** | Split jobs / fixes | Low | Audit confusion | Registry maps job_id → commit; document in `targets_meta.json` provenance block if extended |

---

## 10. Suitability for Future Changes

- **Is the current documentation sufficient for safe modification?** **Mostly no** until canonical execution log matches registry checkpoint range and mirror remediation text is merged; code/tests at **`ebecb34`** are coherent for IP-5 (S4 splits) entry.
- **Missing:** unified execution narrative; explicit production policy for determinism probe; closed IQG High on manifest restore; optional CSF re-verify of `track_b.lock` on scratch.
- **New design/plan required?** **No** — deviations are operational, locale I/O, and one resume-finalize enhancement within the same S3 contract (§5.3).

---

## 11. Final Assessment

| Criterion | Verdict |
|---|---|
| Implementation matches documented reality (code/tests `500d7f2..ebecb34`, scratch claims per log/registry) | **Yes** for T-030–T-035; **Yes** for T-034 real-data acceptance; **Partial** for literal T-036 “single array 4×0:0” wording |
| All deviations now recorded | **No** — nine items in §5; investigator-listed items **adjudicated below** |
| Documentation fit for future work | **No** until §8 reconciliation |
| IQG (4a–4c) | **PASS** with **one open High** (sbatch manifest); non-blocking for IP-4 per gate |

### Adjudication — investigator-listed deviations

| Item | Disposition | Rationale |
|---|---|---|
| Multiple T-036 Slurm attempts (git, UTF-8, OOM + **26281895**) | **Accepted operational remediation** | Root causes documented in RCA; fixes landed in **`0784c15`**, **`13984e3`**, **`ebecb34`**; outcome meets T-034 acceptance |
| CSF manual GPU env beyond `track_b.lock` | **Accepted technical debt** | Required for T-032 gate; **`876d9d9`** updates laptop GPU requirements — formalize on CSF |
| `s3_targets.sbatch` git/stash pattern | **Accepted with mandatory hardening follow-up** | Unblocks dirty home; IQG **4b High** stash-pop risk remains |
| Resume finalize short-circuit vs plan “resume continues encode” | **Accepted intended behaviour** | Does not re-encode; aligns with resume integrity for incomplete heads; extends plan for **complete** heads only (OOM recovery) |
| IQG open High stash-pop manifest risk | **Deferred ops task** (non-blocking) | Per IQG precedent (T-031-M1); route **`execute-implementation-plan`** before next production array |

### Overall verdict

**Acceptable with reconciliation** — Track B S3 target pipeline matches plan §5.3 tensor contract, D4 exception policy, and MIRAGE-compat embedder design; production closure required remediation commits inside the declared slice range and a split finalize job. IP-5 (S4) may proceed on **`ebecb34`** science outputs after living docs reconciliation and optional sbatch manifest hardening before any **re-run** of S3.

### Required follow-up actions

1. Route **`documentation-reconciliation`** with this review path; apply §8 table (priority: merge execution logs + fix slice boundary SHAs).
2. Route **`execute-implementation-plan`**: IQG **4b High** — manifest copy to scratch/tmp before `git pull`, unconditional restore (small ops).
3. Optional: CSF **`create_track_b_env` `INSTALL_GPU=1`** refresh to align scratch env with `requirements-track-b-gpu.txt` / `track_b.lock`.

---

## Appendix — Task acceptance spot-check (artifact-level)

| Criterion (plan) | Evidence |
|---|---|
| T-030 submodule SHAs in registry | `provenance.mirage_fork_commit`, `stablecascade_commit`; D7 decision |
| T-032 shapes / L2 retrieval | `test_mirage_compat_contract.py`, `test_embedders_gpu.py` (+ **26276444**) |
| T-032 VDVAE seed C10 | `embedders.py` `torch.manual_seed(42)` before `embed_latent` |
| T-033 leak check + exceptions | `test_target_index.py`; real-data **6** exceptions in log |
| T-034 `--train-only` required | CLI refuses otherwise (unit tests) |
| T-034 resume identical output | `test_writer_resume_matches_uninterrupted`; finalize path `test_s3_resume_finalize_skips_embedder` |
| T-035 head specs | `test_head_shapes.py` |
| T-036 sbatch partition/array | `s3_targets.sbatch` `gpuL`, `0-3`, offline HF |
| T-036 four heads complete | Registry + log: **N=69566**, jobs **26278489** + **26281895** |
| UTF-8 registry (post-incident) | `test_load_registry_utf8_under_ascii_locale` |
| RCA + IQG | Linked above; IQG **PASS** 2026-12-10 |