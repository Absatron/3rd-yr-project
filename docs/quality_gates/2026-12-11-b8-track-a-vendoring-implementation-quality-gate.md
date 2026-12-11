# Implementation quality gate: B8 Track A vendoring scaffold

**Date:** 2026-12-11  
**Plan:** [docs/workflow_stages/execution_plans/2026-09-10-perception-imagery-latent-ablation-execution-plan.md](../workflow_stages/execution_plans/2026-09-10-perception-imagery-latent-ablation-execution-plan.md) (Track A TA.1–TA.5; B8 scaffold)  
**Execution log:** [docs/implementation_plans/2026-12-11-b8-track-a-vendoring-execution-log.md](../implementation_plans/2026-12-11-b8-track-a-vendoring-execution-log.md)  
**Diff mode:** range `a86fbd3..e901de5` (checkpoint on `origin/main`)  
**Baseline / checkpoint SHAs:** `a86fbd3b8ca49fc30bbdfda4962c2aa6855cc4c1` → `e901de5b32267a61b0277643c4eeb3d956aef050`  
**Authority:** `AGENTS.md` (MIRAGE fidelity — Track A notebook logic unchanged); `runs/registry.yaml` → `tracks.A`, `provenance.mirage_notebook_commit`, `milestones.M2_track_a_gate_pass`  
**Verdict:** **FAIL** (4a scaffold checks **PASS**; 4b **FAIL** — **High ×2 open**; 4c **PASS** — no Critical/High security; Medium ×2 noted)

## 4a Verification

| Check | Command / criterion | Result | Notes |
|-------|---------------------|--------|-------|
| Checkpoint SHAs on `origin/main` | `git rev-parse a86fbd3 e901de5` | **PASS** | Matches execution log slice boundary |
| Vendored notebook sha256 vs `VENDORED.json` + MIRAGE `src` @ D7 | `python3` hash loop + `bash scripts/track_a_gate.sh --step verify-env` | **PASS** | All three notebooks: `json_ok=True`, `src_ok=True`; gate prints `OK: vendored notebook sha256 matches VENDORED.json` |
| `mirage_fork_commit` alignment | verify-env + `paths.yaml` + `runs/registry.yaml` `provenance.mirage_notebook_commit` | **PASS** | `7dbc13fb888df0845ea40c4a8c7375cf0bce626f` consistent |
| `configs/track_a/paths.yaml` vs registry CSF absolutes | Manual compare | **PASS** | `scratch_root` = `csf.scratch_root_absolute` (`/net/scratch/z29707aj/comp30030-mirage-ablation`); `home_repo` = `csf.home_project_dir_absolute`; `manifest_hashes.manifest_sha256` matches `provenance.manifest_sha256` |
| verify-env laptop pattern (B8 acceptance) | `bash scripts/track_a_gate.sh --step verify-env` (2026-12-11 re-run) | **PASS** | Exit **2**; `MISSING_ENV` at `${HOME}/scratch/.../envs/track_a`; prior checks OK — matches execution log T-B8-3 |
| Pre-freeze `track_a.lock` comment pins | Read `configs/environments/track_a.lock` | **PASS** | `# torch==2.1.0` style lines present; pin matrix would run **before** CSF freeze |
| TA.1 full acceptance (exec plan) | “All packages match `track_a.lock`; GPU visible” | **DEFERRED** | Env not created on laptop; **not** B8 scaffold claim — requires CSF env + post-freeze verification (see 4b) |
| No TA.2–TA.5 in slice | Execution log system acceptance | **PASS** | Out of scope |

## 4b Bugbot

**Mode:** `bugbot` Task (`composer-2.5`), `Diff: branch changes`, `Base Branch: a86fbd3b8ca49fc30bbdfda4962c2aa6855cc4c1`.

| Severity | Location | Finding | Status (open/fixed/waived) |
|----------|----------|---------|----------------------------|
| **High** | `scripts/track_a_gate.sh:131-138` (+ success path `192-210`) | After CSF freeze, `track_a.lock` contains unprefixed `pip freeze` lines; pin regex only matches `# pkg==ver` comments → empty `pins`, WARN, **exit 0** on pin block → import probe only → script writes `verify_env_latest.json` with `"status": "pass"`. Violates exec-plan TA.1 “all packages match `track_a.lock`”. | **open** |
| **High** | `scripts/csf/create_track_a_env.sbatch:41-42` | `pip install -r requirements-track-a.txt` before `requirements-track-a-gpu.txt`; CPU file lists `xformers` / torch-dependent stack while pinned `torch==2.1.0` / `torchvision==0.16.0` are only in GPU file. MIRAGE `setup.sh` installs torch in the same tranche as xformers (line 13). Risk: wrong resolver order or failed install on CSF. | **open** |
| Medium | (validator dropped) | — | — |

**4b gate:** **FAIL** (mandatory **High** findings unremediated).

## 4c Security review

**Mode:** `security-review` Task (`composer-2.5`), same diff base `a86fbd3..e901de5`.  
**Scope:** `scripts/csf/create_track_a_env.sbatch`, `scripts/track_a_gate.sh`, `requirements-track-a*.txt`, `configs/environments/track_a.lock`, `configs/track_a/paths.yaml`.

| Severity | Location | Finding | Status |
|----------|----------|---------|--------|
| Medium | `scripts/track_a_gate.sh:123-168` | Same post-freeze lock bypass as 4b — weakens TA.1 integrity control (supply-chain / mistaken env). | **open** |
| Medium | `requirements-track-a-gpu.txt:5-7` (+ unpinned PyPI in `requirements-track-a.txt`) | Unpinned `git+https://…` at HEAD vs MIRAGE `requirements.txt` commit-pinned CLIP; floating PyPI on CSF install path. | **open** |
| — | B8 scripts overall | No secrets, curl/wget, or command injection in new shell/sbatch paths; `git pull --ff-only` + MIRAGE commit check positive. | **reviewed** |

**4c gate:** **PASS** (no Critical/High security validated in B8 diff; Medium findings align with 4b repro/gate integrity).

## Blockers before PIR (step 5)

1. **Fix verify-env** to enforce the **post-freeze** `track_a.lock` (parse `package==version` freeze lines, or `pip`/diff against lock) and **do not** emit TA.1 PASS / `verify_env_latest.json` `"status": "pass"` when pin matrix is skipped.
2. **Fix pip install order** in `create_track_a_env.sbatch` (install GPU/torch stack before or with xformers-dependent requirements — align with MIRAGE `setup.sh`).
3. **Recommended (non-blocking for re-gate High):** Pin git VCS deps to commits (at least CLIP as in MIRAGE upstream).

## CSF `create_track_a_env.sbatch` — may it proceed?

| Question | Answer |
|----------|--------|
| **B8 scaffold vendoring (notebooks, paths, registry)** | **Ready** — 4a PASS for vendoring slice. |
| **Submit sbatch now?** | **Conditional yes** — operational next step per execution log, but **IQG overall FAIL**. Investigator may submit to bootstrap the env **if** they accept monitoring Slurm logs for pip/xformers failures (4b High #2) and **must not** treat a subsequent `verify-env` as TA.1 PASS until 4b High #1 is fixed and gate re-run. |
| **TA.1 / M2 sign-off** | **No** — not until remediations + CSF `verify-env` PASS with real lock enforcement. |

## Recommendation

**Do not proceed to post-implementation-review** for B8 until **4b High** remediations are merged and **implementation-quality-gate is re-run** (expect PASS after fixes).

**Immediate engineering path:** `execute-implementation-plan` — (1) install-order fix in `create_track_a_env.sbatch` / requirements split, (2) `verify-env` lock validation for frozen file, (3) optional VCS pins — then CSF `sbatch`, `verify-env` on CSF, commit frozen `track_a.lock`, re-gate.

After **PASS** or **PASS WITH WAIVERS** (investigator-named): route **post-implementation-review** with this report, [2026-12-11-b8-track-a-vendoring-execution-log.md](../implementation_plans/2026-12-11-b8-track-a-vendoring-execution-log.md), and artifacts under `track_a/`, `configs/track_a/`, `runs/track_a_gate/`.