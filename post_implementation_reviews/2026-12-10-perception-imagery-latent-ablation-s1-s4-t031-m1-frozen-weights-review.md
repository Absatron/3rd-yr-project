# Post-Implementation Review: T-031-M1 (M1 HF Frozen Weights on CSF Scratch)

**Date:** 2026-12-10  
**Reviewer:** AI-assisted (post-implementation-review subagent)  
**Scope:** **T-031-M1** — production execution of plan task **T-031** (selective Hugging Face / MIRAGE frozen weights on CSF scratch, weights manifest population, offline CLIP probe); excludes **T-030** submodules and **T-032+** embedder implementation  
**Problem definition equivalent:** [`docs/workflow_stages/pipeline_definitions/2026-09-06-perception-imagery-latent-ablation-pipeline-definition.md`](../docs/workflow_stages/pipeline_definitions/2026-09-06-perception-imagery-latent-ablation-pipeline-definition.md) (M1 data / frozen encoders)  
**Solution design:** [`docs/workflow_stages/model_designs/2026-09-06-perception-imagery-latent-ablation-option-3.md`](../docs/workflow_stages/model_designs/2026-09-06-perception-imagery-latent-ablation-option-3.md) (shared frozen encoders; HC-02, HC-08)  
**Implementation plan:** [`implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-implementation-plan.md`](../implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-implementation-plan.md) (§ **T-031**)  
**Execution report:** [`implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-execution-log.md`](../implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-execution-log.md) (§ 2026-12-10 T-031-M1); supplementary slice narrative in [`docs/implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-execution-log.md`](../docs/implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-execution-log.md) (§ Slice boundary — T-031-M1)  
**Quality gate:** [`docs/quality_gates/2026-12-10-t031-m1-frozen-weights-implementation-quality-gate.md`](../docs/quality_gates/2026-12-10-t031-m1-frozen-weights-implementation-quality-gate.md) (**PASS**; live CSF cite **`267fa6b`**)  
**Git slice (code):** `c2722a8` (profiles + sbatch) → `0d6f984` (probe/env fix); living docs **`ba958da`**; IQG scoped diff `c2722a8..0d6f984` (range on `main` also contains unrelated IP-3/doc commits — see §5)

---

## 1. Review Scope & Method

- **Implementation version:** CSF Slurm **26272242** (`HF_SKIP_DOWNLOAD=1`, git **`0d6f984`** on job); prior download pass **26271861** (FAILED on probe). Commits **`c2722a8`**, **`0d6f984`**, **`ba958da`**.
- **Artifacts examined:** IQG report (4a–4c, live CSF re-verify); `implementation_plans/` and `docs/implementation_plans/` execution logs; `runs/registry.yaml`, `runs/execution_log.md`; `scripts/csf/hf_selective_download.py`, `hf_selective_download.sbatch`; `requirements-track-b.txt`, `scripts/csf/create_track_b_env.sbatch`; `mirage_ablation/s0/weights_manifest.py`, `mirage_ablation/config/paths.py`; laptop `manifests/model_weights_manifest.json`; `docs/execution/data-and-compute-prerequisites.md`. **Not re-SSH’d to CSF** in this review — production PASS rests on IQG live verification (job log, `sacct`, `du`).
- **Comparison approach:** Plan §T-031 acceptance vs execution log + registry vs on-disk code; classify recorded vs unrecorded deviations; align manifest **write path** vs **hash root** vs registry pointers.

---

## 2. Summary of Findings

| Category | Count |
|---|---|
| Recorded deviations (execution log, registry, docs duplicate log) | 6 |
| Unrecorded deviations (found in this review) | 7 |
| Emergent developments | 5 |
| Documentation gaps (living docs stale vs CSF reality) | 6 |

---

## 3. Plan vs Execution Report

| Planned item | Execution outcome | Recorded in log? | Notes |
|---|---|---|---|
| **T-031** extend `hf_selective_download.py` with `s3_mirage`, `s3_mindeye`, `s3_clip` selective patterns | **As planned / PASS** | Yes | `S3_MIRAGE_FILES` includes plan files **plus** `mid_length_captions_73K.npy` (required for manifest/L9; plan acceptance text names it; profile bullet omits it). |
| Submit `hf_selective_download.sbatch` on **`serial`** | **As planned / PASS** | Yes | Job **26272242** on `serial`; 11:58 elapsed. |
| Run `s0_populate_manifests.py --weights-manifest` with frozen root on scratch | **Different / PASS** | Partially | CLI uses `MIRAGE_ABLATION_DATA_ROOT` for **hashed files**; **writes** JSON to **home** `~/comp30030-mirage-ablation/manifests/` (IQG §Manifest path). Execution log §ops note records overwrite risk; registry still points at scratch path (§5). |
| Acceptance: every listed file exists; manifest `status != empty`, sha256 each | **PASS (CSF)** | Yes | 63 artifacts; log + IQG. Laptop tracked manifest remains **`empty`** (expected for local `data/frozen_weights`). |
| Acceptance: `HF_HUB_OFFLINE=1` CPU probe both CLIP repos | **PASS** | Yes | Job **26272242** log; first job **26271861** failed before probe (`transformers` missing). |
| Acceptance: HF token in home `~/.cache/huggingface`; `HF_HOME` not redirected | **PASS (production run)** | Yes | Sbatch sets only `HF_HUB_CACHE` on scratch. |
| **T-031-M1** governance: complete before S3 production embedders | **COMPLETE** | Yes | `D_T031_M1_hf_weights_before_s3`; `pipeline_order` T-031-M1 `complete`; `M1_data_ready.status: complete`. |
| Single green Slurm job for download + probe + manifest | **Different / PASS** | Yes | Two-job remediation: **26271861** (downloads) → **26272242** (`HF_SKIP_DOWNLOAD=1`, probe + manifest). Documented in `runs/execution_log.md` and `docs/implementation_plans/` slice. |
| Plan §T-031 checkboxes `[ ]` | **Not updated** | No | Plan file still shows open checkboxes despite M1 completion. |

---

## 4. Execution Report vs Actual Implementation

| Area | Expected (per plan/report) | Actual implementation | Recorded? |
|---|---|---|---|
| `hf_selective_download.py` profiles | Three named profiles; no full-repo expansion | Implemented; `mid_length_captions_73K.npy` in `s3_mirage` allow list | Partially |
| Offline probe | Config + tokenizer from cache | `verify_clip_offline` sets `HF_HUB_OFFLINE`; requires `transformers`; **fails if `HF_HOME` env set** (even default home) | IQG 4b **open** |
| Retry after partial job | Not in plan text | `--skip-download`, `HF_SKIP_DOWNLOAD=1` in sbatch | Yes (docs slice) |
| CPU env for probe | Plan implies track_b / hub stack | `transformers==4.37.2` added to `requirements-track-b.txt`; sbatch `pip install -r` if import missing; `create_track_b_env.sbatch` import probe includes `transformers` | Partially |
| Manifest output location | Plan: `manifests/model_weights_manifest.json` (repo-relative) | **Authoritative populated file on CSF home clone**, not scratch; hashes reflect scratch `frozen_weights` | IQG yes; registry **no** |
| Registry `hf_selective_t031_m1.weights_manifest` | Implied scratch SoT for large data | Path **`~/scratch/.../manifests/model_weights_manifest.json`** — **does not match** job write path | **No** |
| Laptop `manifests/model_weights_manifest.json` | Often empty locally | Git-tracked; `status: empty`, `root` = Mac `data/frozen_weights` | IQG **Expected empty** |
| `data-and-compute-prerequisites.md` | Manifest on scratch with weights | Line says “`model_weights_manifest` on scratch” without home-clone caveat | **No** |
| `docs/CSF/csf-environment.md` | Ops for HF sync | **No** `hf_selective` / T-031 submit or manifest path section | **No** |
| Unit tests for HF script | Plan silent | None (`tests/**` grep — IQG N/A) | N/A |
| Slice boundary in canonical execution log | IP-3 style boundary expected | Rich boundary only in **`docs/implementation_plans/...`** duplicate; canonical `implementation_plans/...` lacks slice table + completion amendment | **No** |
| `baseline_sha` for slice | — | Docs duplicate cites `8ddc4b5`; first T-031 code commit **`c2722a8`** | **No** |

---

## 5. Unrecorded Deviations (Critical)

| Deviation | Impact | Why it matters | Recommended action |
|---|---|---|---|
| **Registry `weights_manifest` path = scratch** vs **production write = CSF home `manifests/`** | Medium–high | Agents routing on `registry.yaml` will look on scratch and miss populated manifest / sha256 authority. | Reconcile `runs/registry.yaml` → `hf_selective_t031_m1.weights_manifest` to home path + add `weights_manifest_hashes_root: $SCRATCH/data/frozen_weights` (or equivalent split). |
| **Git-tracked laptop manifest is `empty`** while CSF home holds populated JSON | Medium | `git pull` / laptop `s0_populate_manifests.py` **without** `MIRAGE_ABLATION_DATA_ROOT` can **overwrite CSF home manifest** with empty Mac root (user-flagged; execution log ops note only on canonical log). | Reconciliation: document **never** run `--weights-manifest` on laptop/CSF without scratch `DATA_ROOT`; optional guard in CLI or pre-commit; consider **not** tracking populated manifest in git (policy). |
| **Dual execution log paths** (`implementation_plans/` vs `docs/implementation_plans/`) with divergent T-031-M1 detail | Medium | Slice boundary, deviations, and `baseline_sha` exist only under `docs/` copy. | Single authority path or cross-link; merge T-031-M1 slice into canonical log (documentation-reconciliation). |
| **Plan §T-031 acceptance checkboxes** still `[ ]` | Low | Misleading milestone state for IP-4 readers. | Mark complete + note two-job production pattern (plan v1.x). |
| **`data-and-compute-prerequisites.md`** implies manifest on scratch | Low–medium | Conflicts with `paths.manifests_dir()` + sbatch `cd` home repo. | Amend M1 / Source B: manifest JSON in **home clone**; hashed blobs on scratch. |
| **No `csf-environment.md` recipe** for T-031-M1 resubmit / `HF_SKIP_DOWNLOAD` | Medium | Future retries rely on tribal knowledge (26271861 → 26272242). | Add sbatch example, log paths, env vars, manifest authority. |
| **IQG diff range `c2722a8..0d6f984` on `main` includes non-T-031 commits** | Low | Provenance blur when bisecting T-031-only changes. | Record `t031_m1_code_commits: [c2722a8, 0d6f984]` in registry (already has `git_commit: 0d6f984` for job). |

---

## 6. Emergent Developments

| Development | Trigger | Current state | Should be documented as |
|---|---|---|---|
| **`transformers` in CPU track_b stack** | Probe `ModuleNotFoundError` on **26271861** | Pinned `4.37.2` in `requirements-track-b.txt` | **Accepted behaviour** for T-031 probe; amend plan T-031 / T-001 env notes |
| **`--skip-download` + `HF_SKIP_DOWNLOAD=1` retry path** | Re-download cost after successful **26271861** downloads | Shipped in py + sbatch | **Accepted operations pattern** for probe/manifest-only reruns |
| **Runtime `pip install` in hf sbatch** | Missing `transformers` in existing env | Conditional install before probe | **Technical debt** (IQG 4b/4c open — reproducibility vs `track_b.lock`) |
| **Strict `HF_HOME` env ban in probe** | R17 token/cache split | Raises if `HF_HOME` in environ | **Follow-up hardening** (IQG High open — false-fail on login shells) |
| **Partial supersession of job `23495715`** | Earlier incomplete sync | Fully superseded by **26272242** | **Accepted** — note in prerequisites only |

---

## 7. Validation Enablement Review

**N/A** — scientific ingest / weights milestone; no product validation strategy in scope.

---

## 8. Documentation Reconciliation Actions

| Document | Change needed | Reason |
|---|---|---|
| `runs/registry.yaml` → `jobs.hf_selective_t031_m1` | Set `weights_manifest` to `~/comp30030-mirage-ablation/manifests/model_weights_manifest.json`; add explicit `frozen_weights_root` on scratch; optional `manifest_authority: csf_home_clone` | Registry contradicts IQG + job log (§5) |
| `implementation_plans/…-execution-log.md` (canonical) | Import or link **Slice boundary — T-031-M1**, completion amendment, deviations from `docs/implementation_plans/…` duplicate; keep ops note on manifest overwrite | Avoid split-brain execution logs |
| `implementation_plans/…-implementation-plan.md` § **T-031** | Check off acceptance criteria; document two-job pattern (`HF_SKIP_DOWNLOAD`), `mid_length_captions_73K.npy` in `s3_mirage`; manifest write path (home) vs hash root (scratch) | Plan still shows open boxes and omits operational truth |
| `docs/execution/data-and-compute-prerequisites.md` | M1 frozen weights paragraph: correct manifest **file** location; warn against laptop populate | Says “manifest on scratch” |
| `docs/CSF/csf-environment.md` | New § **T-031 / hf_selective_download**: sbatch from scratch `-D`, env vars (`MIRAGE_ABLATION_DATA_ROOT`, `HF_HUB_CACHE`, `HF_SKIP_DOWNLOAD`), log path, resubmit after probe-only failure | No CSF ops doc for this gate |
| `manifests/README.md` | State CSF production manifest is populated on **CSF home** when `MIRAGE_ABLATION_DATA_ROOT` points at scratch; laptop copy may stay `empty` | Prevents mistaken local run |
| `AGENTS.md` or plan §6 provenance | Policy: do not commit populated `model_weights_manifest.json` from laptop; CSF home is runtime SoT unless copied intentionally | Git-tracked empty manifest + overwrite risk |

---

## 9. Risks Introduced by Deviations

| Risk | Source | Likelihood | Impact | Mitigation |
|---|---|---|---|---|
| **Populated CSF home manifest replaced by empty laptop run** | `write_weights_manifest` + git-tracked empty JSON + `paths.manifests_dir()` in repo | Medium | High (S3 L9 caption sha drift; false `empty` status) | Reconciliation actions §8; CSF-only populate; CLI guard if `root` lacks expected artefacts |
| Wrong manifest path on scratch during S3/T-032 | Registry scratch path | Medium | Medium (delayed debug) | Fix registry; preflight check in IP-4 |
| **Probe false-fail** when `HF_HOME` inherited on login | `verify_clip_offline` | Medium | Low–medium | IQG 4b hardening before interactive retries |
| **`--skip-download` without artefact preflight** | Retry path | Low | Medium if cache incomplete | IQG 4b medium item; verify before S3 GPU |
| **Env drift** from sbatch `pip install` | Ad-hoc install in **26272242** | Medium | Low–medium | Re-run `create_track_b_env.sbatch` or refresh `track_b.lock` with transformers |
| **Stale plan checkboxes** | T-031 `[ ]` | High (reader error) | Low | Doc reconciliation |

---

## 10. Suitability for Future Changes

- **Is the current documentation sufficient for safe modification?** **Partially.** Execution narrative and IQG are strong for **what ran** on CSF; **manifest authority** and **registry paths** are inconsistent; CSF runbook for T-031 is thin.
- **Missing for safe IP-4 (weights-consuming) work:** Clear single source for `model_weights_manifest.json` path on CSF; explicit “do not populate on laptop” rule in prerequisites + AGENTS; optional commit policy for manifest JSON.
- **New design/plan required?** **No** for continuing **T-030 / T-032** — reconcile docs and optional IQG hardening. **T-030** remains a separate blocker for GPU embedders.

---

## 11. Final Assessment

| Criterion | Verdict |
|---|---|
| T-031 **functional** acceptance on CSF (artefacts on scratch, offline CLIP probe, populated manifest at job end) | **Yes** (IQG PASS + job **26272242**) |
| Code slice `c2722a8` / `0d6f984` matches reported profiles and remediation | **Yes** |
| Living docs + registry **literally** match manifest path and ops contract | **No** |
| All deviations recorded in **one** authoritative execution log | **No** |
| Documentation fit for future work without tribal knowledge | **Partial** — reconciliation required |

### Readiness verdict

**Acceptable to proceed** with **IP-4 planning and non-GPU S3 prep** that depends on **scratch frozen weights** and **CSF home populated manifest**, contingent on:

1. **`documentation-reconciliation`** applying §8 (especially registry manifest path and overwrite warning).
2. **T-030** completion before **T-032** GPU production (unchanged; not part of this slice).

**Not blocking M1 weights gate:** IQG **PASS**; `M1_data_ready` complete; `mirage_hf_weights_incomplete` narrative cleared in logs/registry milestones.

**Recommended routing:**

1. **`documentation-reconciliation`** — authority: this review §8.
2. **`execute-implementation-plan`** (backlog, pre–T-032 GPU) — IQG open 4b/4c items: `HF_HOME` handling, `--skip-download` preflight, env restore in `verify_clip_offline`, reduce sbatch runtime pip drift.
3. **Investigator / ops** — if CSF home `model_weights_manifest.json` shows Mac `root` + `empty`, re-run on CSF only: `MIRAGE_ABLATION_DATA_ROOT=$SCRATCH/data python scripts/s0_populate_manifests.py --weights-manifest` from home repo (per execution log ops note).

### Required Follow-Up Actions

1. Run **`documentation-reconciliation`** with this review path as authority.
2. Correct **`runs/registry.yaml`** `weights_manifest` path and document home vs scratch roles.
3. Unify or cross-link **canonical vs `docs/implementation_plans/`** execution log for T-031-M1 slice.
4. Schedule **code hardening** from IQG 4b before heavy S3 GPU work (optional waiver documented in gate).
5. Establish **manifest populate policy** (CSF-only, git ignore vs intentional sync) to prevent home-clone overwrite.