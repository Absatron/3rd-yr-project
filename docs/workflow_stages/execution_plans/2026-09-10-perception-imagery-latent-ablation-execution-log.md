# Execution Log: Perception-to-Imagery Latent-Target Ablation

**Plan:** `2026-09-10-perception-imagery-latent-ablation-execution-plan.md`  
**Slug:** `perception-imagery-latent-ablation`  
**Model design:** Option 3 (dual-track hybrid)  
**Started:** 2026-09-10  
**Overall status:** **IN PROGRESS** — **M2** Track A S12 gate on CSF @ git **`db16005`** — materialise/preflight **PASS** (**26417200**); TA.2 train failed **26417372** (PYTHONPATH) + **26418479** (papermill env); chain **resubmitted** **26418572** → **26418573** → **26418574** → **26418576** (**PENDING**); **HG-2** after `gate_report.json`. Track B **S5+** blocked on **M2** / **HG-2**.
**Verdict:** N/A (gate incomplete)

---

## Summary

Kickoff (2026-09-10) created docs and registry. **2026-10-03–05:** CSF home/scratch layout, SSH multiplexing, miniforge, AWS CLI v2, Hugging Face login (`Absatron`), and `huggingface_hub<1.0` pin verified on CSF. **Investigator confirmed NSD Data Access Agreement submitted and approved** (2026-10-21). Scratch has no per-user quota; 3-month inactive-file cleanup applies.

**2026-10-21 (execute-experiment):** `mirage_ablation/` S0 scaffold + manifest JSON committed (`d9e745d`); Slurm smoke **PASS** (job `23495544`); M0 `sync_m0_metadata.sh` dry-run + real sync **in progress** on scratch; selective HF download submitted (job `23495715`). **HG-0 not signed.** Track A vendoring still open.

---

## Plan approval

| Field | Value |
| ----- | ----- |
| Plan document | `docs/workflow_stages/execution_plans/2026-09-10-perception-imagery-latent-ablation-execution-plan.md` |
| Approved | 2026-09-10 |
| Approved by | Investigator |
| Git commit at kickoff | `c9e89c2b65553c77c5f89330a84e664a04be8c1a` |

---

## Active blockers

| ID | Blocker | Impact | Resolution |
| -- | ------- | ------ | ---------- |
| ~~B1~~ | ~~NSD Data Access form~~ | — | **Resolved** — investigator confirmed submitted/approved; manual received |
| ~~B2~~ | ~~NSD-Imagery access~~ | — | **Resolved** — same DUA; paths in prerequisites doc |
| ~~B3~~ | ~~HF/AWS path to data~~ | — | **Resolved 2026-10-05** — smoke on CSF |
| ~~B4~~ | ~~`mirage_ablation/` + `scripts/s0_*`~~ | — | **Resolved 2026-10-21** — S0 scaffold committed |
| ~~B5~~ | ~~CSF access~~ | — | **Resolved 2026-10-02** |
| ~~B6~~ | ~~CSF repo/scratch layout~~ | — | **Resolved 2026-10-03** |
| ~~B7~~ | ~~HG-0 investigator sign-off~~ | — | **Resolved 2026-10-22** — manifest `1.0.0` frozen |
| ~~**B8**~~ | ~~`track_a/` + MIRAGE env not vendored~~ | — | **Resolved 2026-12-11** — notebooks @ D7 `7dbc13f`; `scripts/track_a_gate.sh`, `configs/track_a/paths.yaml`, `create_track_a_env.sbatch` |
| ~~B9~~ | ~~Slurm smoke not recorded~~ | — | **Resolved 2026-10-21** — job `23495544` |
| ~~B10~~ | ~~M0 scratch sync in progress~~ | — | **Resolved 2026-10-21** — log `2026-10-21T16:15:38+01:00`; ~12G `data/raw` |
| **B11** | CLIP semantic audit **not re-run** | Setting B / S0.2 | Weights on scratch (**T-031-M1** Hub CLIP); `clip_audit_status` still `pending_weights` until S0.2 audit re-executed — not an HF download blocker |
| ~~**B12**~~ | ~~S1–S4 ingest CLIs not implemented~~ | — | **Resolved 2026-12-10** IP-5 — S4 splits + leakage checklist; CSF **26285151** @ **`fef1554`**; `tracks.B.package_status: s1_s4_implemented` |
| ~~**B13**~~ | ~~T-011 imagery beta row mapper~~ | — | **Resolved 2026-12-09** — `e635c8a`; T-015 **26202382** PASS (8/8 behav after sync **26201734**) |
| ~~**B14**~~ | ~~T-014 production S1 ingest~~ | — | **Resolved 2026-12-10** — 8/8 `s1_report` PASS; IQG + PIR + doc reconciliation on `origin/main` |
| ~~**B15**~~ | ~~Track A **mirage_dataset** + TA.2–TA.5 driver~~ | — | **Resolved 2026-12-13** (implementation) — IQG **PASS** + materialise/preflight **PASS** job **26417200**; execution **in progress** (GPU chain pending queue) |

---

## Milestone tracker

| Milestone | Target stages | Status | Notes |
| --------- | ------------- | ------ | ----- |
| **M0** — Manifest frozen | S0 | **COMPLETE** | HG-0 signed 2026-10-22; SHA256 in registry |
| **M1** — Data ready | S1–S4 | **COMPLETE** | HG-1 signed **2026-12-11**; packet `runs/20261210-s4-production/`; IP-5 **26285151** @ `fef1554`; Setting B deferred **B11** |
| **M2** — Track A gate pass | TA.1–TA.5 | **IN PROGRESS** | TA.1 **PASS**; materialise+preflight **PASS** **26417200**; TA.2 fails **26417372**/**26418479** fixed @ **db16005**; chain **26418572–26418576** — `runs/20261211-s12-gate-setting_a-combined/run.json` |
| M3 — Track B ridges fit | S5–S6 | NOT STARTED | — |
| M4 — Latent cache complete | S7 | NOT STARTED | — |
| M5 — Decoder metrics | S8 | BLOCKED | Requires M2 for reporting |
| M6 — Reconstructions | S9–S10 | NOT STARTED | — |
| M7 — Parity confirmed | parity | NOT STARTED | — |
| M8 — Primary inference | S11 Setting A | NOT STARTED | — |
| M9 — Secondary inference | S11 Setting B | NOT STARTED | — |
| M10 — Repro bundle | export | NOT STARTED | — |

---

## Human checkpoint gates

| Gate | Status | Signed | Notes |
| ---- | ------ | ------ | ----- |
| HG-0 — Manifest freeze | **SIGNED** | 2026-10-22 | Investigator; manifest `1.0.0` |
| HG-1 — Leakage checklist | **SIGNED** | 2026-12-11 | Investigator; 10 PASS + L3/L7 DEFERRED; packet `runs/20261210-s4-production/` |
| HG-2 — Track A S12 gate | PENDING | — | After M2 |
| HG-3 — Parity audit | PENDING | — | — |
| HG-4 — Setting B branch | PENDING | — | — |
| HG-5 — Manuscript stats | PENDING | — | — |

---

## Infrastructure checklist (investigator + CSF) — 2026-10-21

| # | Item | Status |
| - | ---- | ------ |
| 1 | NSD DUA submitted/approved | **Done** (investigator) |
| 2 | CSF SSH + agent multiplex | **Done** — `AGENTS.md` |
| 3 | HF CLI logged in on CSF | **Done** — `hf auth whoami` → Absatron |
| 4 | AWS `s3 ls` NSD bucket `--no-sign-request` on CSF | **Done** |
| 5 | Scratch space adequate | **Done** — shared Lustre; fair use; 3-month cleanup |
| 6 | Manifests populated (M0 / HG-0) | **Populated** — freeze after HG-0 sign-off |
| 7 | Slurm smoke | **Done** — `23495544` |

---

## Task log

### CSF bootstrap — 2026-10-05 (investigator terminal)

| Task | Result |
| ---- | ------ |
| `module load miniforge` → Python 3.12.8 | **PASS** |
| `huggingface_hub` 2.2.0 download | **FAIL** (httpx2 bug) |
| Downgrade `huggingface_hub>=0.26,<1.0` | **PASS** |
| `hf auth login` + smoke download `.gitattributes` | **PASS** |
| AWS CLI v2 user install + `s3 ls` NSD | **PASS** |
| Scratch layout present, empty data | **PASS** |

### Execute-experiment — M0/S0 scaffold — 2026-10-21

| Task | Result |
| ---- | ------ |
| CSF `git pull` @ `d9e745d` | **PASS** |
| Slurm smoke `scripts/csf/slurm_smoke.sbatch` | **PASS** — job `23495544`, exit `0:0` |
| M0 `DRYRUN=1 sync_m0_metadata.sh` on CSF | **PASS** |
| M0 real sync (background) | **IN PROGRESS** — log `~/scratch/.../runs/m0_sync_2026-10-21.log` |
| S0 manifest population (official `cue_pair_list.xlsx`) | **PASS** — 18 stimuli; hashes in repo |
| Overlap audit (Setting A exact COCO) | **PASS** vs MIRAGE mask — subj 2/5/7 `exact_seen` matches `load_nsd`; doc + `compare_mirage_training_split.py` |
| Selective HF download | **SUBMITTED** — Slurm `23495715` |
| HG-0 sign-off | **NOT DONE** (by design) |

**M1 plan (next):** After M0 sync completes, submit `sync_m1_perception_subj.sbatch` with `SUBJ=01`…`08` sequentially (~45–65 GB/subject); then S1 ingest CLIs.

### Execute-experiment — M1 kickoff — 2026-10-22

| Task | Result |
| ---- | ------ |
| CSF `git pull` (`d9e745d` → `ec39711`) | **PASS** |
| M0 verify: log end `2026-10-21T16:15:38+01:00`; `data/raw` ≈12G | **PASS** |
| M0 verify: `nsd_stim_info_merged.csv`, `cue_pair_list.xlsx` on scratch | **PASS** |
| M0 verify: imagery betas subj01–08 (~1.3–1.7G/subj) | **PASS** |
| HF selective job `23495715` (`sacct`) | **UNKNOWN** — SlurmDB `Connection refused` on login node |
| HF artifacts on scratch | **PARTIAL** — captions `.npy` only; no CLIP weights (HF dataset has no `*clip*` paths) |
| S0.2 CLIP audit re-run | **SKIPPED** — weights absent (B11) |
| M1 `sbatch` subj01 (plain) | **FAIL** — multicore requires ≥2 CPUs |
| M1 `sbatch --cpus-per-task=2 --export=SUBJ=01` | **SUBMITTED** — job `23630151`, partition `multicore`, node `node1229` |
| S1–S4 ingest | **DEFERRED** — no ingest CLIs in repo (B12) |

**Monitor M1 subj01:**

```bash
ssh -o BatchMode=yes csf3 'squeue -u z29707aj; tail -f ~/comp30030-mirage-ablation/slurm-m1-subj-23630151.out'
ssh -o BatchMode=yes csf3 'sacct -j 23630151 --format=JobID,State,ExitCode,Elapsed -X'
du -sh ~/scratch/comp30030-mirage-ablation/data/raw/nsd/betas/subj01
```

**After subj01 COMPLETED:** submit `SUBJ=02` … `08` (one at a time). Repo `sync_m1_perception_subj.sbatch` patched with `#SBATCH --cpus-per-task=2` (push + `git pull` on CSF).

### Execute-experiment — M1 continuation — 2026-10-26

| Task | Result |
| ---- | ------ |
| CSF `git pull` (`ec39711` → `498738a`) | **PASS** (miniforge module absent on login node; pull succeeded) |
| Verify subj01 on scratch | **PASS** — `du -sh` **61G**; `sacct -j 23630151` **COMPLETED** `0:0`, elapsed **00:07:20** |
| Verify subj02–08 on scratch | **PASS** — no perception beta dirs (only subj01 present) |
| M1 `sbatch --export=SUBJ=02` (script includes `--cpus-per-task=2`) | **SUBMITTED** — job `23816141`, partition `multicore`, state **PENDING** (Reason=Priority; Slurm est. `StartTime=2026-11-02 03:15`) |
| M1 subj03–08 | **NOT STARTED** — waiting for subj02 **COMPLETED** per plan |

**Monitor M1 subj02:**

```bash
ssh -o BatchMode=yes csf3 'squeue -j 23816141'
ssh -o BatchMode=yes csf3 'sacct -j 23816141 --format=JobID,State,ExitCode,Elapsed -X'
ssh -o BatchMode=yes csf3 'tail -20 ~/comp30030-mirage-ablation/slurm-m1-subj-23816141.out'
ssh -o BatchMode=yes csf3 'du -sh ~/scratch/comp30030-mirage-ablation/data/raw/nsd/betas/subj02'
```

**When subj02 COMPLETED (~45–65G):** submit `SUBJ=03` … `08` sequentially (one sbatch at a time).

### Execute-experiment — M1 serial partition — 2026-10-26

| Task | Result |
| ---- | ------ |
| Diagnose multicore queue | subj02 job `23816141` **PENDING (Priority)** ~2h+; `scontrol` est. start ~4 days; not a script error |
| Test subj03 on multicore | Job `23824709` also **PENDING (Priority)** — same queue behaviour |
| Cancel multicore jobs | `scancel 23816141`, `scancel 23824709` |
| M1 subj02 on **`serial`** | **SUBMITTED** job `23824802` — **RUNNING** immediately (`node921`) |
| Repo default partition | `sync_m1_perception_subj.sbatch` → `#SBATCH -p serial`, 1 CPU (docs updated) |

**Policy:** All remaining M1 perception syncs use **`serial`** only. Use **`multicore`** later for S1–S2 ingest / parallel CPU, not for `aws s3 sync`.

### Execute-experiment — M1 subj02 complete, subj03 started — 2026-10-26 (evening)

| Task | Result |
| ---- | ------ |
| CSF `git pull` | `498738a` → `d98f7db` (serial sbatch default + docs) |
| subj02 job `23824802` | **COMPLETED** `0:0`, `00:45:48`, scratch **62G** |
| subj03 on **`serial`** | **COMPLETED** job `23827408` (`0:0`, ~23 min); scratch **~50G** |
| Duplicate subj03 job `23826369` | Overlap with agent submit — **`scancel`** if still queued/running |
| Laptop → CSF SSH | **BLOCKED** ~18:23 UTC — DNS resolution failure; cluster jobs unaffected |

**Remaining:** Submit `SUBJ=04` … `08` sequentially on **`serial`** (investigator manual chain).

### M1 subj04 failed — 2026-10-26 / follow-up 2026-10-27

| Item | Detail |
| ---- | ------ |
| Job `23828368` | **FAILED** `1:0`, ~31 min; scratch **36G** (expect ~45–65G) |
| Cause | `AWS_IO_SOCKET_TIMEOUT` on CSF compute node → S3 (not laptop VPN) |
| Action | Re-`sbatch --export=SUBJ=04`; `sync_m1_perception_subj.sbatch` updated with retry passes |

### Kickoff — 2026-09-10

| Task | Result |
| ---- | ------ |
| K1–K3 scaffolding | **PASS** |
| K4–K6 package/GPU/HF bulk | **DEFERRED** |

---

## Next tasks (ordered)

1. **Investigator:** Approve `implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-implementation-plan.md` and record decisions **D1–D8** (especially **D1** beta version, **D3** storage layout, **D4** S3 target exceptions).
2. Route **`execute-implementation-plan`** on that document (B12); production S1 runs blocked until **D1** is recorded.
3. Resolve B11 — CLIP checkpoint source; unblocks Setting B (D8) and leakage items L3/L7 at HG-1.
4. ~~Vendor `track_a/` + MIRAGE env (B8)~~ — **done 2026-12-11** (@ D7 `7dbc13f`).
5. ~~CSF `create_track_a_env.sbatch` → TA.1 `verify-env`~~ — **done 2026-12-11** (job **26336152**).
6. **M2 / TA.2–TA.5:** GPU chain **26418572–26418576** on CSF — monitor `sacct`; on gate **COMPLETED** → Table 1 review → **`experiment-quality-gate`** → **HG-2** (investigator).

---

## 2026-12-13 — Track A S12 gate slice (TA.2–TA.5) — CSF execution

| Field | Value |
|-------|--------|
| `run_id` | `20261211-s12-gate-setting_a-combined` |
| `baseline_sha` (CSF home) | `2f6f28f` |
| `manifest_sha256` | `4c6f3f8ea8db94aaa636248117a7ca41545e9be46bb3bc5acd4e1c790a69cfa8` |
| TA.1 | **PASS** (job **26336152**, 2026-12-11) |
| Materialise + preflight | **PASS** — Slurm **26417200** `0:0`; `preflight-20261213T160733Z` |
| TA.2 train | **PENDING** — array **26418572** `{0-3}` (retry after **26417372**/**26418479** fails) |
| TA.3 inference | **PENDING** — **26418573** (afterok **26418572**) |
| TA.4 eval | **PENDING** — **26418574** (afterok **26418573**) |
| TA.5 gate | **PENDING** — **26418576** (afterok **26418574**) |
| `gate_report.json` | Not produced yet |
| Verdict | **IN_PROGRESS** |

**Monitor (investigator / next agent turn):**

```bash
ssh -o BatchMode=yes csf3 'squeue -u z29707aj; sacct -j 26418572,26418573,26418574,26418576 --format=JobID,State,ExitCode,Elapsed -P'
```

**On FAILED array task:** `tail ~/scratch/comp30030-mirage-ablation/runs/slurm-logs/track-a-<stage>-<jobid>_<task>.out`

**Ad-hoc (pilot):** Eval job **26417375** cancelled — resubmitted as **26417377** with `afterok:26417373` only.

## 2026-12-13 — B16 Track A preventative gate hardening

| Field | Value |
|-------|--------|
| Slice | Fail-fast `verify-runtime` / serial smoke before **gpuL**; registry `gate_readiness` |
| Implementation | **COMPLETE** @ IQG **PASS** (`aa60af4`); CSF smoke **26419361** **COMPLETED** `0:0` |
| Operations | **Partial** — pilot **26419488** **OUT_OF_MEMORY** (ridge cell 9); `--mem=120G` policy; retry **26419888** pending |
| Execution log | `docs/implementation_plans/2026-12-13-b16-track-a-gate-readiness-execution-log.md` (v1.1) |
| PIR | [2026-12-13 B16 gate readiness](../../../post_implementation_reviews/2026-12-13-perception-imagery-latent-ablation-b16-track-a-gate-readiness-review.md) |
| Doc reconciliation | [2026-12-13 B16 documentation reconciliation](../../documentation_reconciliations/2026-12-13-perception-imagery-latent-ablation-b16-track-a-gate-readiness-documentation-reconciliation.md) |
| **Not in slice** | **M2** / **HG-2** full S12 gate — route **`execute-experiment`** after pilot **PASS** + investigator authorizes full chain per `gate_readiness.note` |

## 2026-12-11 — Track A S12 gate slice (historical pre-B15)

| Field | Value |
|-------|--------|
| `baseline_sha` | `1d3ccab` |
| TA.2–TA.5 | **BLOCKED** @ pre-B15 probe |
| Verdict | **BLOCKED** — superseded by 2026-12-13 kickoff above |

---

## Readiness: route to execute-experiment? — 2026-10-21

| Question | Answer |
| -------- | ------ |
| Infrastructure + legal access ready? | **Yes** |
| Manifests ready without S0? | **No** — item 6 is **not** satisfied |
| Track A training now? | **No** — needs M0, M1, scaffolding |
| **Start execute-experiment for data + S0 + scaffold?** | **Yes** |

**Verdict:** Clear to **route execute-experiment** for Slurm smoke, scratch sync (M0-sized then M1), package scaffold, and S0 manifest population — **not** for Track A GPU gate until M0/HG-0 and M1 progress.

---

## Tracker run IDs

No experiment runs logged yet.

---

## 2026-12-09 — T-004b v3 beta arrays (M1 gate)

**CSF:** BatchMode SSH; repo **7cb95b8**. Perception + imagery v3 arrays **26187311**, **26187312** — **COMPLETED** `0:0` all tasks. **Acceptance PASS** (session counts + S3 dryrun 0 deltas; imagery `betas_nsdimagery.hdf5` 8/8). **v3 format probe** job **26197737** submitted. Detail: `runs/execution_log.md` § 2026-12-09 acceptance.

---

## 2026-12-10 — IP-3 S2 preprocess (Track B implementation)

**Milestone:** **IP-3 S2 complete** — Setting A **8/8** `s2_report.json` **`pass: true`**; code **`b9e2c7c`** on `origin/main` (slice **`2bc1ad6`** + IQG fix). **T-024 Slurm** plan checkbox **PARTIAL** (array **26271590** FAILED; production via login-node serial CLI — see implementation execution log). **Setting B** perception norms **deferred** until B11 / `clip_audit_status` weights path. Detail: `implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-execution-log.md` § Slice boundary — IP-3; `runs/registry.yaml` → `pipeline_order.IP-3_S2_preprocess`.

---

## 2026-12-10 — IP-4 S3 targets (T-036 production)

**Status:** **COMPLETE** — T-036 production targets on scratch: four heads **`69566/69566`**, `targets_meta.json` + run record **`20261210-s3-shared-train-only`**. Array **26278489** tasks 0/1/3 **`0:0`**; task 2 OOM → finalize job **26281895** @ **`ebecb34`**. [IQG PASS](../../../docs/quality_gates/2026-12-10-ip4-s3-targets-implementation-quality-gate.md) (`500d7f2..ebecb34`); [PIR IP-4 S3](../../../post_implementation_reviews/2026-12-10-perception-imagery-latent-ablation-s1-s4-ip4-s3-targets-review.md) (reconciliation applied). **Next:** IP-5 / S4 per implementation plan. Detail: `implementation_plans/2026-10-27-perception-imagery-latent-ablation-s1-s4-ingest-execution-log.md` § IP-4; `runs/execution_log.md`; `runs/registry.yaml` → `ip4_s3_targets_*`.

---

## Recommendations

- Keep `ssh -Y csf3` master open when agents run remote commands.
- Do not put HF tokens in repo `.env`; CSF token is in `~/.cache/huggingface/` on cluster home.
- After M6+: `statistical-review`. Leakage concerns: `reproducibility-investigator`.
