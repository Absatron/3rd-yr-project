# Investigator decision — Track A TA.2: no pilot / full train + pre-check gate (Abdullah)

**Date:** 2026-12-14  
**Decided by:** Abdullah (investigator)  
**Status:** **ACTIVE** — supersedes pilot-canary policy (B16.2 **`--array=0-0`** / 2×240G)

## Context correction

Recent smoke/run failures included **data/contract issues** (e.g. values returning **`None`**, path/contract mismatches) — **not** memory errors. Treat **engineering and data-contract** failures as preventable with pre-checks; **do not** rely on a separate low-tier GPU canary to discover import/argv/None bugs.

## Decision (policy)

### 1. End pilot-canary TA.2 trains

- **Do not** use the **2×240G `--array=0-0`** pilot pattern going forward.
- **Next and subsequent TA.2 submits:** full production array **`--array=0-3`** (subjects **1, 2, 5, 7**) at tier **`gpuL_4gpu_500G`** (`#SBATCH -p gpuL -G 4 --mem=500G`), aligned with MIRAGE paper **512 GB** host RAM spec and CSF `sbatch --test-only` evidence.
- If a runtime error still appears after pre-checks: **fix root cause and rerun the full train array** (no stepping down to smaller canary tiers).

### 2. In-flight job **26421326** (historical pilot)

- Policy **supersedes** pilot-as-gate; **do not `scancel` 26421326** unless investigator explicitly requests cancellation.
- **26421326 is not a gating dependency** for the next full train submit. Outcome (COMPLETED / FAILED / still PENDING) is **informational only**; **do not block** TA.2 **`--array=0-3`** on pilot completion.
- If **26421326** runs, it uses **obsolete** 2×240G sbatch at submit time — results are **not** authoritative for production tier decisions.

### 3. Mandatory pre-check stack before any `gpuL` TA.2+ submit

**Hard gate:** **`gate_readiness.smoke_pass`** + serial smoke job **COMPLETED** (`track_a_smoke.sbatch` = preflight + **verify-runtime** / L3+L5). No gpuL train/inference/eval without fresh smoke evidence after materialise or env/lock changes.

| Priority | Layer | Action |
|----------|-------|--------|
| **P0** | **L0** | Static: `runs/registry.yaml` **`train_resource_tier`** matches `scripts/csf/track_a_train.sbatch` (`-G`, `--mem`, `-p`) |
| **P0** | **L1** | `sbatch --test-only` with **exact** train flags (partition, `-G 4`, `--mem=500G`, walltime) |
| **P0** | **L2** | `bash scripts/track_a_gate.sh --step verify-env` (vendoring, lock verify, core imports) |
| **P0** | **L4** | `python3 -m mirage_ablation.track_a preflight` or `--step preflight` after materialise |
| **P0** | **L3/L5** | `track_a_smoke.sbatch` or `--step smoke` — **required** before gpuL |
| **P1** | **L7** | `papermill_cli train --subject N --dry-run` under `track_a_gate_env.sh` — **recommended** (~seconds); confirms papermill invocation path; **does not** execute notebook cells |

**Out of scope for pre-check (accept full-train risk):** ridge host RAM beyond smoke cell 4, multi-day compute, queue (`QOSGrpGRES`).

### 4. Trade-offs (explicit)

- **Time over incremental tiers:** one **4×500G** full array vs 120→240→pilot cycles.
- **Time over serial pre-check:** ~5–15 min serial smoke + login checks vs gpuL queue + early FAIL.
- **Rerun cost:** engineering mistakes → fix + **full** `--array=0-3` again (no pilot shortcut).

## Implementation authority

- `scripts/csf/track_a_train.sbatch` — **`-G 4` `--mem=500G`**; submit **`--array=0-3`** (no pilot-only comment as policy)
- `runs/registry.yaml` → `tracks.A.gate_readiness`, `train_slurm_policy`, `precheck_policy`
- Related: `docs/implementation_plans/2026-12-13-b16-2-track-a-train-oom-tier-execution-log.md` (pilot tier **historical**)

## Supersedes

- Pilot-first gating in B16.2 execution log and registry notes tying **`--array=0-3`** to **26421326** COMPLETED.
- Partial overlap with **2026-12-13** max-memory forward tier (4×500G); this decision adds **no-pilot** + **pre-check stack** as binding policy.

## Recommended additions — pre-runtime coverage for cells 5–8 (2026-12-14)

**Purpose:** Close the **pre-runtime gap** between current smoke (**Train cells 0–4**) and ridge/load paths in **cells 5–8**, where **`None`** and path/contract bugs can surface **without** needing gpuL queue time. These recommendations **strengthen** the existing **L0–L5** stack; they **do not** replace the **4×500G** full train for **ridge host RAM (cell 9+)** — **OOM on ridge remains a real-run problem** accepted under production tier policy.

| # | Recommendation | Rationale |
|---|----------------|-----------|
| **R1** | **Extend papermill / notebook smoke past cell 4:** run **cells 5–8** on a **tiny fixture dataset** (login/`serial`, minutes) so execution-time **`None`** and early data-binding failures appear **before** any TA.2 gpuL submit. Builds on **L7** dry-run and **L3** nbclient smoke; target stop cell **8** (still **below** ridge cell **9**). | Surfaces contract/data bugs that dry-run and argparse smoke miss. |
| **R2** | **Extend L0 parity to the data manifest:** in addition to **registry `train_resource_tier` ↔ `track_a_train.sbatch`**, resolve and **existence-check** every path and **subject ID** that **cells 5–8** consume (aligned with materialise + `mirage_dataset` layout), failing closed before submit. | Preflight today checks the tree holistically but not **per-cell manifest** parity; closes tier/path drift like registry-vs-sbatch for **data contracts**. |
| **R3** | **Enforce L5 in `track_a_train.sbatch`:** train must **not** launch unless the **L3/L5** serial smoke job has **passed** (e.g. read `runs/registry.yaml` → `gate_readiness.smoke_pass` and documented smoke job **COMPLETED** / freshness rule) — **hard blocker in sbatch**, not comments and registry policy alone. | Prevents gpuL spend when mandatory smoke was skipped or stale after env/materialise changes. |