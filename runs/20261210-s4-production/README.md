# HG-1 review packet — IP-5 S4 (Setting A boundary)

**Study:** `perception-imagery-latent-ablation`  
**Plan:** `implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-implementation-plan.md` §10  
**Production job:** Slurm **26285151** (`COMPLETED` `0:0`, git **`fef1554`**)  
**Human gate:** `HG-1_leakage_checklist` — **signed** 2026-12-11 (investigator)  
**Milestone:** `M1_data_ready` — **complete** (HG-1 signed per T-051)  
**Code authority:** production scratch artefacts stamped **`fef1554`**; B11/IQG remediations on **`1dd94ad`** (`origin/main`) — Setting A bytes unchanged (no CSF resubmit)

This packet indexes evidence for HG-1 at the S4 boundary. Setting A splits and leakage results are authoritative on CSF scratch; copies in this directory are for repo review only.

## §10 checklist

| Item | Location |
|------|----------|
| Leakage checklist JSON | [leakage_checklist.json](./leakage_checklist.json) (repo copy); scratch run record: `/net/scratch/z29707aj/comp30030-mirage-ablation/runs/20261210-hg1-leakage-setting_a/leakage_checklist.json` |
| pytest JUnit XML | [pytest.xml](./pytest.xml) (CSF `test_splits` + `test_leakage_checklist` from job 26285151) |
| `split_meta.json` | [split_meta.json](./split_meta.json); full artefact tree: `/net/scratch/z29707aj/comp30030-mirage-ablation/data/processed/splits/4c6f3f8ea8db/setting_a/` |
| `s1_report.json` ×8 | `/net/scratch/z29707aj/comp30030-mirage-ablation/runs/20261210-s1-shared-subjNN/s1_report.json` (`NN` = 01 … 08) |
| `s2_report.json` ×8 | `/net/scratch/z29707aj/comp30030-mirage-ablation/runs/20261210-s2-setting_a-subjNN/s2_report.json` (`NN` = 01 … 08) |
| `targets_meta.json` | `/net/scratch/z29707aj/comp30030-mirage-ablation/data/processed/targets/targets_meta.json` |
| Decisions D1–D8 | [decisions_snapshot.yaml](./decisions_snapshot.yaml); authority `runs/registry.yaml` → `implementation_decisions` |

## Production summary (unchanged)

- **Setting A:** `train_rows=191882`; test / tune imagery index rows **72** each; `mirage_parity.all_subjects_match=true`
- **Leakage:** **10 PASS**, **2 DEFERRED** (L3 `setting_b_unavailable:B11`, L7 `s0_3_pending`), **0 FAIL**, exit code **0**
- **Setting B:** not built (CLI exit **2**, `clip_audit_status=pending_weights`, B11)

## Related docs

- IQG: initial `docs/quality_gates/2026-12-10-ip5-s4-splits-implementation-quality-gate.md` (**FAIL** on `fef1554` only); authoritative **PASS** — `docs/quality_gates/2026-12-11-ip5-s4-splits-implementation-quality-gate-rerun.md` (remediation **`1dd94ad`** on `origin/main`)
- Implementation execution log: § Slice boundary — IP-5 S4 splits + HG-1
- Registry: `runs/registry.yaml` → `ip5_s4_splits_production`, `milestones.M1_data_ready`, `human_gates.HG-1_leakage_checklist`