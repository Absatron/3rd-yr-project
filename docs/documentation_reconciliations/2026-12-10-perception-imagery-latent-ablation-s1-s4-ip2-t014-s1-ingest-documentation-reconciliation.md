# Documentation Reconciliation Summary: IP-2 T-014 Production S1 Ingest (+ M1 ROI)

**Date:** 2026-12-10  
**Reconciler:** AI-assisted (documentation-reconciliation)  
**Based on Review:** [post_implementation_reviews/2026-12-10-perception-imagery-latent-ablation-s1-s4-ip2-t014-s1-ingest-review.md](../../post_implementation_reviews/2026-12-10-perception-imagery-latent-ablation-s1-s4-ip2-t014-s1-ingest-review.md)  
**Solution design:** [docs/workflow_stages/model_designs/2026-09-06-perception-imagery-latent-ablation-option-3.md](../workflow_stages/model_designs/2026-09-06-perception-imagery-latent-ablation-option-3.md) (unchanged)  
**Implementation plan:** [implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-implementation-plan.md](../../implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-implementation-plan.md) (v1.0 → v1.1)

---

## Documents Updated

| Document | Version (Before → After) | Change Types Applied |
|---|---|---|
| Implementation plan (`…-s1-s4-ingest-implementation-plan.md`) | v1.0 → v1.1 | Alignment, Evolution, Clarification, Constraint update |
| `docs/CSF/csf-environment.md` | — | Evolution, Clarification |
| `runs/registry.yaml` | — | Clarification, Alignment |
| Solution design | — | (not changed) |
| Post-implementation review | — | (immutable) |

---

## Applied Changes

| # | Change | Classification | Source Review Section | Document & Section Updated |
|---|---|---|---|---|
| 1 | Session-batch HDF5 read (`_masked_beta_matrix`); parity HDF5 transpose vs `_masked_nifti_native_vector` | Evolution | §8 row 1 (T-012) | Implementation plan § T-012 |
| 2 | `multicore_small -n 4 --mem=16G` submit policy; `--overwrite`; remediation job chain; optional scratch run-record authority | Alignment | §8 row 2 (T-014); §5 | Implementation plan § T-014; §5.1 run records |
| 3 | **D-T014-pilot** cross-reference; T-015 gate vs separate smoke | Clarification | §8 row 3 (T-015) | Implementation plan § T-015 |
| 4 | R1 voxel band → “typical” + subj06 17 907 documented as non-automatic FAIL | Clarification | §8 row 1; §5 subj06 | Implementation plan § T-013 acceptance |
| 5 | IP-2 exit criteria + `t014_production_git_commit` pointer | Alignment | §8; §10 | Implementation plan §7.1 |
| 6 | New **S1 production ingest** Slurm subsection (partition contrast vs M1 serial sync) | Evolution | §8 row 6 | `docs/CSF/csf-environment.md` § Slurm |
| 7 | `provenance.t014_production_git_commit: 0127fdf`; subj06 `voxel_count` / note on `subject_pass` | Clarification | §8 row 7 | `runs/registry.yaml` |
| 8 | Run-record policy: scratch authoritative; repo copy optional (closes T-014 checkbox ambiguity in plan) | Constraint update | §8 row 8; §10 follow-up #2 | Implementation plan §5.1; T-014 acceptance |

---

## Deferred (outside documentation-reconciliation skill scope)

| Item | PIR §8 / follow-up | Owner | Recommended action |
|---|---|---|---|
| **Execution log stale rows** (“T-014 BLOCKED”, “IP-2 BLOCKED”) | Row 4 | Parent / living-doc editor | At top of stale §§268–280 and §352–357 in `implementation_plans/…-s1-s4-ingest-execution-log.md`, add: *Superseded — authoritative: §2026-12-10 T-014 closeout; PIR [2026-12-10 T-014](../../post_implementation_reviews/2026-12-10-perception-imagery-latent-ablation-s1-s4-ip2-t014-s1-ingest-review.md); reconciled [doc reconciliation](./2026-12-10-perception-imagery-latent-ablation-s1-s4-ip2-t014-s1-ingest-documentation-reconciliation.md).* Append one-line pointer in `runs/execution_log.md` if not already present for 2026-12-10 T-014 closeout. |
| **`s1_ingest.sbatch` header comments** | Row 5 (comment-only) | `execute-implementation-plan` or manual | Replace “scaffold / pre-T-004b” with production status; note that **submit-time** `-p multicore_small -n 4 --mem=16G` overrides file `#SBATCH -p serial`. |
| **`AGENTS.md` run-record policy** | Row 8 | Orchestrator / investigator | Skill does not edit `AGENTS.md`. **Recommended policy (aligned with plan §5.1 v1.1):** S1 `run.json` + `s1_report.json` **source of truth on scratch** (`$SCRATCH/runs/`); laptop `runs/` keeps registry, execution logs, and small probes unless investigator runs optional archive. Add under living-docs table or CSF section when approved. |
| **Optional archive 8× run records to repo** | §10 follow-up #2 | `execute-implementation-plan` (backlog) | `rsync` scratch `20261210-s1-shared-subjNN` → `runs/` or document permanent scratch-only archival. |

---

## Routed to `execute-implementation-plan` (PIR §10, non-blocking)

| Item | Reason |
|---|---|
| Skip `os.replace` promote when `s1_report.pass` is false | IQG 4b Medium — code change |
| Optional unit test for missing ROI preflight | Backlog hardening |
| `s1_ingest.sbatch` comment-only production header | See deferred table above |
| Optional 8× run-record copy to git `runs/` | Operational backlog |

---

## Explicitly Not Changed

| Area | Reason |
|---|---|
| Solution design (`option-3.md`) | PIR §8 did not require Track B design edits |
| Frozen study execution plan prose (`docs/workflow_stages/execution_plans/`) | Not required by PIR §8 |
| Post-implementation review | Immutable historical record |
| Implementation execution log body / `runs/execution_log.md` | Documentation-reconciliation skill forbids execution log edits; deferred with pointer text above |
| `scripts/csf/s1_ingest.sbatch` source | Skill forbids source/script edits; engineering follow-up |
| `AGENTS.md` | Outside skill allow-list; policy recorded in §5.1 + recommended text above |

---

## Final Assessment

- Documentation reflects implemented reality: **Yes** for IP-2 T-014 functional acceptance (8/8 PASS on scratch, multicore_small policy, reader/parity behaviour, D-T014-pilot, provenance SHA, subj06 voxels).
- Remaining known gaps: execution-log supersession pointers (deferred); sbatch header comments; optional repo run-record archive; `AGENTS.md` mirror of scratch run-record policy; code debt on failed-`pass` promote (IQG).

### Remaining Gaps

- Living execution logs still contain superseded “BLOCKED/scaffold” mid-file rows until pointer append (deferred).
- `s1_ingest.sbatch` on-disk header still misleading until comment edit.
- Repo `runs/` lacks copied `20261210-s1-shared-subjNN` trees (accepted scratch authority unless archive task runs).

---

Workflow for this **IP-2 T-014** slice is **documentation-reconciled** for plan, CSF environment, and registry. Retroactive updates do not require re-execution unless you change prospective behaviour (e.g. mandate repo run-record copies or serial S1 submits).