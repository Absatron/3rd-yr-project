# Documentation Reconciliation Summary: T-031-M1 Frozen HF Weights (M1)

**Date:** 2026-12-10  
**Reconciler:** AI-assisted (documentation-reconciliation)  
**Based on Review:** [post_implementation_reviews/2026-12-10-perception-imagery-latent-ablation-s1-s4-t031-m1-frozen-weights-review.md](../../post_implementation_reviews/2026-12-10-perception-imagery-latent-ablation-s1-s4-t031-m1-frozen-weights-review.md)  
**Solution design:** [docs/workflow_stages/model_designs/2026-09-06-perception-imagery-latent-ablation-option-3.md](../workflow_stages/model_designs/2026-09-06-perception-imagery-latent-ablation-option-3.md) (unchanged)  
**Implementation plan:** [implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-implementation-plan.md](../../implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-implementation-plan.md) (v1.1 → v1.2)

---

## Documents Updated

| Document | Version (Before → After) | Change Types Applied |
|---|---|---|
| `runs/registry.yaml` | — | Alignment, Clarification |
| Implementation plan (`…-ingest-implementation-plan.md`) | v1.1 → v1.2 | Alignment, Clarification, Evolution |
| Implementation execution log (canonical `implementation_plans/…-execution-log.md`) | v1.1 → v1.2 (change log) | Alignment, Correction |
| `docs/implementation_plans/…-execution-log.md` (mirror) | — | Clarification (authority pointer) |
| `docs/execution/data-and-compute-prerequisites.md` | — | Correction, Clarification |
| `docs/CSF/csf-environment.md` | — | Evolution, Clarification |
| `manifests/README.md` | — | Clarification, Constraint update |
| `AGENTS.md` | — | Constraint update |
| `runs/execution_log.md` | — | Alignment |
| Solution design | — | (not changed) |
| Post-implementation review | — | (immutable) |

---

## Applied Changes

| # | Change | Classification | Source Review Section | Document & Section Updated |
|---|---|---|---|---|
| 1 | `weights_manifest` → CSF home path; add `frozen_weights_root`, `weights_manifest_hashes_root`, `manifest_authority`, `t031_m1_code_commits`; pipeline acceptance wording | Alignment | §8 row 1 | `runs/registry.yaml` → `jobs.hf_selective_t031_m1`, `pipeline_order` acceptance |
| 2 | T-031 checkboxes complete; `mid_length_captions_73K.npy` in `s3_mirage`; two-job `HF_SKIP_DOWNLOAD` ops; home vs scratch manifest; `transformers` probe pin; §5.1 manifest row | Alignment, Evolution | §8 row 3; §6 | Implementation plan § T-031, §5.1; Reconciliation Change Log v1.2 |
| 3 | Merge **Slice boundary — T-031-M1** + completion amendment; `baseline_sha` = `c2722a8`; PIR/reconciliation links on tracked task | Alignment, Correction | §8 row 2; §5 | Canonical execution log |
| 4 | Authority banner → canonical log for T-031-M1 slice | Clarification | §8 row 2 | `docs/implementation_plans/…-execution-log.md` header |
| 5 | M1 paragraph: manifest JSON on home clone; never `--weights-manifest` without `MIRAGE_ABLATION_DATA_ROOT` | Correction | §8 row 4 | `data-and-compute-prerequisites.md` status + M1 |
| 6 | New **T-031 / hf_selective_download** CSF subsection (submit, env, retry, manifest authority) | Evolution | §8 row 5 | `docs/CSF/csf-environment.md` |
| 7 | CSF populate policy + workflow warning on S0.4 | Constraint update | §8 row 6 | `manifests/README.md` |
| 8 | Agent policy: CSF home manifest SoT; no laptop populate without scratch root | Constraint update | §8 row 7 | `AGENTS.md` |
| 9 | Pointer to PIR + this reconciliation summary | Alignment | §11 | `runs/execution_log.md` |

---

## Explicitly Not Changed

| Area | Reason |
|---|---|
| Solution design (`option-3.md`) | PIR §8 did not require design edits |
| Post-implementation review | Immutable historical record |
| Source code | Out of scope for documentation-reconciliation (IQG 4b hardening deferred to `execute-implementation-plan`) |
| `docs/implementation_plans/…-implementation-plan.md` duplicate | PIR §8 targeted canonical `implementation_plans/` plan only |
| Study execution log (`docs/workflow_stages/execution_plans/…-execution-log.md`) | Not listed in PIR §8 reconciliation table |
| IQG report | Historical gate artifact; registry/docs now align with IQG manifest path note |

---

## Final Assessment

- **Functional T-031-M1 on CSF:** Yes (PIR §11; IQG PASS, job **26272242**).
- **Living docs + registry match manifest path and ops contract:** **Yes** after this reconciliation (home clone JSON + scratch hash root).
- **Single authoritative execution log for T-031-M1 slice:** **Yes** (canonical log; `docs/` mirror cross-linked).

### Remaining Gaps (PIR follow-up, not doc reconciliation)

- **Code:** IQG 4b open items (`HF_HOME` probe handling, `--skip-download` preflight, reduce sbatch runtime `pip install` drift) — route to `execute-implementation-plan` before heavy S3 GPU work.
- **T-030:** Submodule pins still required before T-032 GPU production (unchanged).
- **Optional:** CLI guard or git policy for populated manifest JSON beyond documented “do not commit from Mac” rule.

---

Workflow for this **T-031-M1** slice cycle is **documentation-reconciled**. Retroactive plan/log updates do not require re-running Slurm **26272242** unless you change prospective behaviour (e.g. mandatory re-hash after weight file changes).