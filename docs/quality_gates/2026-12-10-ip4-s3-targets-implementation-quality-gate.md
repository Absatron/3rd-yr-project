# Implementation quality gate: IP-4 S3 targets (T-030–T-036)

**Date:** 2026-12-10  
**Plan:** [implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-implementation-plan.md](../implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-implementation-plan.md) (Phase 3, T-030–T-036)  
**Execution log:** [implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-execution-log.md](../implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-execution-log.md) (§ IP-4 slice boundary, § 2026-12-10 IP-4 S3 CSF continuation)  
**Diff mode:** range `500d7f2..ebecb34` (4b/4c via natural-language scope on slice files)  
**Baseline / checkpoint SHAs:** `500d7f2913d1ffd3a4c2c9c388cf288753cd88c2` → `ebecb34` (`fix(s3): skip embedder load when resume head is complete`); docs-only follow-ups `d85fd98`, `9d475d7` on `main` are outside the code checkpoint  
**Verdict:** **PASS** (4a green on laptop + CSF spot-check; T-036 **26281895** evidence matches log; core S3/provenance/embedder slice sound — one **open High** sbatch manifest-restore edge case, non-blocking for IP-4 acceptance per precedent [T-031-M1 IQG](./2026-12-10-t031-m1-frozen-weights-implementation-quality-gate.md))

## 4a Verification

| Check | Command / criterion | Result | Notes |
|-------|---------------------|--------|-------|
| Plan-scoped unit tests | `python3 -m pytest tests/unit -q` (laptop, HEAD `9d475d7`) | **PASS** | **54 passed, 1 skipped** (executor logged 52 passed at `ebecb34`; +2 tests from slice commits, no code on `d85fd98`/`9d475d7`) |
| Targets / compat / shapes | Implicit in `tests/unit` (targets, `mirage_compat`, `head_shapes`) | **PASS** | Exit 0 |
| Provenance UTF-8 regression (T-036) | `LANG=C PYTHONUTF8=0 python3 -m pytest tests/unit/test_provenance.py -q` | **PASS** | **5 passed** |
| Registry milestone | `runs/registry.yaml` → `IP-4_S3_targets` | **PASS** | `status: complete`, `baseline_sha: 500d7f2`, `checkpoint_commit: ebecb34`, `completed_at: 2026-12-10`, notes cite **26278489** + **26281895**, N=69566, 6 D4 exceptions |
| Execution log alignment | IP-4 § verdict COMPLETE, job IDs, checkpoint `ebecb34` | **PASS** | Matches registry; Slurm **26276444** (T-032 GPU), **26281895** (retrieval finalize) documented |
| CSF `targets_meta.json` (optional) | `ssh -o BatchMode=yes csf3` — list heads | **PASS** | `['text', 'image_cls', 'vdvae', 'retrieval_hidden']` (4 heads) |

**Log hygiene note:** The IP-4 “Slice boundary” table in the execution log still lists an older `baseline_sha` / `checkpoint_commit` pair (`33c02d5` / `500d7f2`). **Authoritative slice boundary for this gate:** user request + `runs/registry.yaml` (`500d7f2` → `ebecb34`). Recommend reconciling the table in a docs-only edit during PIR.

**Commits in range `500d7f2..ebecb34` (7):** all IP-4-related (embedders, provenance UTF-8, sbatch, S3 CLI/writer, tests, RCA/docs). No unrelated feature work in range.

## 4b Bugbot

**Mode:** `natural language`, subagent `composer-2.5` ([Bugbot](d0aee1fe-7879-4583-80a4-cbd4b919720d)).

| Severity | Location | Finding | Status (open/fixed/waived) |
|----------|----------|---------|----------------------------|
| High | `scripts/csf/s3_targets.sbatch:45-48` | If `git stash pop` fails after stashing populated CSF `model_weights_manifest.json`, job warns and continues; working tree may hold empty git stub — weakens HG-0 manifest authority on home clone | **open** (harden: copy manifest to `$SCRATCH`/tmp before pull, restore unconditionally) |
| — | `mirage_ablation/targets/cli.py`, `writer.py` | S3 finalize short-circuit / resume when head complete — no high-severity logic bugs | **PASS** |
| — | `mirage_ablation/mirage_compat/embedders.py` | Float32 L2 norm on `dim=2` — parity OK | **PASS** |
| — | `mirage_ablation/provenance.py` | UTF-8 `read_text` for registry/run records on ASCII CSF locale | **PASS** |
| Info | `writer.py` / corrupt partial HDF5 | Operational delete-and-resume; documented in RCA | **open** (ops) |
| Info | `finalize_complete_head` | Trusts `rows_done` attrs without shape cross-check | **open** (manual-attrs edge case) |

## 4c Security review

**Applicable** (provenance, sbatch, HF offline paths, GPU requirements); subagent `composer-2.5` ([Security Review](c4708662-8ac0-4c40-8fa9-a38940f2e494)).

| Severity | Location | Finding | Status (open/fixed/waived) |
|----------|----------|---------|----------------------------|
| — | Scoped slice | No High/Critical; no hardcoded secrets; `HF_HUB_OFFLINE=1` + scratch `HF_HUB_CACHE` in T-036 sbatch | **PASS** |
| Low | `mirage_ablation/targets/writer.py` (~233) | `np.load(..., allow_pickle=True)` on captions — trust boundary is scratch `frozen_weights/` | **open** (harden if captions are plain strings) |
| Low | `scripts/csf/s3_targets.sbatch:42-44` | Continue on failed `git pull` — code-integrity softening on shared cluster | **open** |
| Info | `provenance.py`, `cli.py`, `requirements-track-b-gpu.txt` | Path join sanitization, `--manifest` dev knob, VCS/wandb supply chain | **open** (informational) |

## Blockers before PIR (step 5)

- None for IP-4 scientific/implementation acceptance (T-034 real-data criteria met per log + CSF meta).

**Recommended before next production Slurm array (IP-5 or re-run):**

- Fix **4b High** sbatch manifest backup/restore (do not rely on stash pop alone).
- Optional: address 4c Low items on caption pickle and fail-closed `git pull` policy.

## Recommendation

Proceed to **post-implementation-review** for the IP-4 slice (`500d7f2` → `ebecb34`) before starting **IP-5 S4** — attach this report, the implementation execution log § IP-4, and CSF evidence (**26281895**). Route sbatch manifest hardening to **`execute-implementation-plan`** as a small ops task (need not block PIR).