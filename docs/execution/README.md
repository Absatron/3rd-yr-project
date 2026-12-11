# Execution Artifacts Index

**Study:** Perception-to-Imagery Latent-Target Ablation (Option 3 — Dual-Track Hybrid)  
**Workflow step:** 4 — `execute-experiment`  
**Kickoff date:** 2026-09-10

This directory collects **operational execution documentation** (data prerequisites, compute planning, investigator checklists). Authoritative workflow artifacts remain under `docs/workflow_stages/`.

---

## Documents

| Document | Description |
| -------- | ----------- |
| [../CSF/ssh-access.md](../CSF/ssh-access.md) | CSF3 SSH, Duo, ControlMaster — **required for execute-experiment on cluster** |
| [../../AGENTS.md](../../AGENTS.md) | Agent index (executor SSH, paths, gates) |
| [data-and-compute-prerequisites.md](./data-and-compute-prerequisites.md) | Two data sources (NSD S3 vs MIRAGE HF), milestone download checklist (M0–M2), compute table, dependency gates, investigator action list |
| [../workflow_stages/execution_plans/2026-09-10-perception-imagery-latent-ablation-execution-plan.md](../workflow_stages/execution_plans/2026-09-10-perception-imagery-latent-ablation-execution-plan.md) | Approved execution plan (scripts, stages, acceptance criteria) |
| [../workflow_stages/execution_plans/2026-09-10-perception-imagery-latent-ablation-execution-log.md](../workflow_stages/execution_plans/2026-09-10-perception-imagery-latent-ablation-execution-log.md) | Live execution log (task outcomes, blockers, gate sign-offs) |

---

## Repository paths (execution runtime)

| Path | Role |
| ---- | ---- |
| `runs/registry.yaml` | Study metadata, milestone status, manifest hashes, gate outcomes |
| `runs/execution_log.md` | Append-only investigator narrative |
| `runs/{run_id}/run.json` | Per-job structured log (created when jobs run) |
| `manifests/` | S0 frozen test manifest and audit files |
| `data/raw/` | NSD and NSD-Imagery after AWS sync |
| `data/frozen_weights/` | Selective MIRAGE HF checkpoints |
| `artifacts/` | Model outputs (ridge, latents, reconstructions, metrics) |
| `track_a/` | MIRAGE notebooks for S12 gate (vendored 2026-12-11 @ D7 `7dbc13f`) |
| `mirage_ablation/` | Track B package — S1–S4 ingest implemented (IP-5); HG-1 packet under `runs/20261210-s4-production/` |

---

## Current status

| Item | Status |
| ---- | ------ |
| Execution plan | Approved 2026-09-10 |
| CSF3 bootstrap (miniforge, aws, hf) | **Ready** (2026-10-05) — `docs/CSF/csf-environment.md` |
| Agent SSH (ControlMaster) | `AGENTS.md` + `.cursor/rules/csf-remote-execution.mdc` |
| NSD DUA | **Confirmed** (investigator, 2026-10-21) |
| HG-0 manifest freeze | **Signed** 2026-10-22 (`manifest 1.0.0` in registry) |
| M1 v3 betas (T-004b) | **PASS** 2026-12-09 — arrays 26187311 / 26187312 |
| IP-1 / IP-2 S1 (T-014) | **Complete** — 8/8 `s1_report` PASS (2026-12-10) |
| IP-3 S2 Setting A | **Complete** — 8/8 subjects |
| IP-4 S3 targets | **Complete** — 4 heads, N=69566 |
| IP-5 S4 + IQG | **Complete** — Setting A splits; IQG **PASS** @ `1dd94ad` (re-gate 2026-12-11) |
| T-031-M1 frozen weights | **Complete** — job **26272242** |
| **M1 milestone** (`M1_data_ready`) | **Complete** — HG-1 signed 2026-12-11 |
| HG-1 leakage checklist | **Signed** 2026-12-11 |
| IP-5 PIR | **Acceptable with reconciliation** — `post_implementation_reviews/2026-12-11-…-ip5-s4-splits-review.md` |
| GPU training / S5+ | **Not started** (blocked until HG-1 signed) |
| `track_a/` MIRAGE gate | Vendored; CSF `create_track_a_env.sbatch` + TA.1 verify-env next |

**Immediate next step:** Investigator **HG-1** sign-off on leakage packet; then record in `runs/registry.yaml` and proceed toward Track A vendoring (B8) / post-IP-5 PIR as planned.

---

## Workflow context

See [scientific-workflow-overview.md](../workflows/scientific-workflow-overview.md) for the full dual-track pipeline. After execution completes, invoke `statistical-review` (Step 5).
