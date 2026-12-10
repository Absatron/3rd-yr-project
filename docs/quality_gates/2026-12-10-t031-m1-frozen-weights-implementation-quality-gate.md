# Implementation quality gate: T-031-M1 frozen weights (T-031 production)

**Date:** 2026-12-10  
**Plan:** [implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-implementation-plan.md](../implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-implementation-plan.md) (§ T-031)  
**Execution log:** [implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-execution-log.md](../implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-execution-log.md) (§ 2026-12-10 T-031-M1)  
**Diff mode:** range `c2722a8..0d6f984` (4b/4c scoped to HF slice files; range also contains unrelated IP-3 S2/doc commits — Bugbot/Security used natural-language scope below)  
**Baseline / checkpoint SHAs:** `c2722a8` (T-031 download slice) → `0d6f984` (offline-probe fix); docs/registry **`ba958da`**  
**Verdict:** **PASS** (production job **26272242** + code slice satisfy T-031 acceptance; **DEFERRED** live CSF manifest/artifact spot-check until investigator restores `ssh -Y csf3`; open 4b hardening items tracked below — not M1 blockers)

## 4a Verification

| Check | Command / criterion | Result | Notes |
|-------|---------------------|--------|-------|
| Unit tests for HF script | `tests/**` grep `hf_selective` | **N/A** | No dedicated unit tests in plan scope |
| CLI help / import | `python3 scripts/csf/hf_selective_download.py --help` | **PASS** (exit 0) | `--skip-download`, `--verify-offline-clip`, profiles `s3_mirage` / `s3_mindeye` / `s3_clip` |
| Script syntax | `ast.parse` on `hf_selective_download.py` | **PASS** | |
| Job **26272242** Slurm state | `sacct` (gate session, before SSH drop) | **PASS** | **COMPLETED** `0:0`, End `10/12/26 15:48` — matches execution log |
| Offline CLIP probe (T-031) | `~/scratch/.../runs/slurm-logs/hf-26272242.out` tail (gate session) | **PASS** | `offline probe OK: openai/clip-vit-large-patch14`; `offline probe OK: laion/CLIP-ViT-bigG-14-laion2B-39B-b160k` |
| Weights manifest at job end | Same log line | **PASS** | `wrote .../manifests/model_weights_manifest.json (populated, 63 files)` |
| Frozen artefacts on scratch | `du -sh` mirage_hf / mindeyev2 / hf_hub_cache (gate session) | **PASS** | ~8.7G / ~21G / ~21G |
| Laptop `manifests/model_weights_manifest.json` | On-disk JSON | **Expected empty** | `status: empty`, laptop `data/frozen_weights` root — weights live on CSF only |
| **CSF live re-verify** (manifest still populated, file sizes) | `ssh -o BatchMode=yes csf3` | **DEFERRED** | ControlMaster missing; BatchMode **exit 255** at gate close. Investigator: `ssh -Y csf3` then confirm `manifests/model_weights_manifest.json` `status: populated`, scratch roots unchanged; re-run `s0_populate_manifests --weights-manifest` if git pull overwrote with laptop empty stub |

**T-031 acceptance (plan):**

| Criterion | Result |
|-----------|--------|
| Files on scratch + manifest sha256 populated at production run | **PASS** (job log + gate-session `du`; manifest populated at job time) |
| `HF_HUB_OFFLINE=1` CPU probe both CLIP repos | **PASS** (job log) |
| Token in home `~/.cache/huggingface`; `HF_HOME` not redirected in sbatch | **PASS** (committed sbatch: only `HF_HUB_CACHE` on scratch; job completed) |

## 4b Bugbot

**Mode:** `natural language` — `scripts/csf/hf_selective_download.py`, `hf_selective_download.sbatch`, `requirements-track-b.txt`, `create_track_b_env.sbatch` (subagent `composer-2.5`, [review](35a72276-0706-4f6e-a8f3-7c0f61a69168)).

| Severity | Location | Finding | Status (open/fixed/waived) |
|----------|----------|---------|----------------------------|
| High | `scripts/csf/hf_selective_download.py:101-102` | `verify_clip_offline` fails if **any** `HF_HOME` is set; R17 allows default home path — false-fail risk | **open** (batch job **26272242** had unset `HF_HOME`; harden before interactive retries) |
| Medium | `scripts/csf/hf_selective_download.py:141-158` | `--skip-download` does not preflight mirage/mindeye files before manifest | **open** |
| Medium | `scripts/csf/hf_selective_download.py:97-108` | No explicit `hub_cache` existence check before probe | **open** |
| Medium | `scripts/csf/hf_selective_download.sbatch:34` | Fallback `pip install -r requirements-track-b.txt` may drift env vs lock | **open** |
| Low | `scripts/csf/hf_selective_download.py:99-100` | Offline env vars not restored in `finally` | **open** |
| Low | `scripts/csf/hf_selective_download.py:141-142` | `--skip-download` without verify exits 0 with no work | **open** |
| Low | `scripts/csf/hf_selective_download.sbatch:37` | `HF_SKIP_DOWNLOAD` only accepts `1`, not `true` | **open** |

**Slice correctness (no bugs filed):** `not args.skip_download` gating per profile; `HF_SKIP_DOWNLOAD=1` retry path matches failed-then-pass production sequence (**26271861** → **26272242**); `transformers==4.37.2` pin addresses root cause of first failure.

## 4c Security review

**Applicable** (HF token/cache, sbatch env, pip on cluster); subagent `composer-2.5`, same scoped files ([review](4ffcee6a-7146-439a-84ee-f035241be5e8)).

| Severity | Location | Finding | Status (open/fixed/waived) |
|----------|----------|---------|----------------------------|
| — | Scoped files | No secrets committed; `HF_HUB_CACHE` on scratch only; offline probe uses `local_files_only=True` | **PASS** |
| Low | `scripts/csf/hf_selective_download.sbatch` (startup) | Inherited `HF_HOME` not unset before downloads (probe checks only at verify time) | **open** (defense in depth; mitigated in production run) |
| Informational | `hf_selective_download.sbatch:34` | Runtime `pip install` supply-chain / reproducibility | **open** (informational) |

## Blockers before PIR (step 5)

- None for **M1 closure** on code + production log evidence.
- **Investigator follow-up (non-blocking):** DEFERRED CSF spot-check above; optional hardening for open 4b/4c items before heavy S3 GPU (T-032).

## Recommendation

Proceed to **post-implementation-review** for T-031-M1 slice (`c2722a8` / `0d6f984` / `ba958da`) with plan + execution log + this report. After SSH restore, run deferred manifest spot-check and log outcome in `runs/execution_log.md`. Route open High/Medium 4b items to **`execute-implementation-plan`** when tightening skip-download / `HF_HOME` guards.