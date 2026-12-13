# B16.2 — Track A train OOM @ 120G gpuL cap — execution log

**Baseline SHA:** `d5b58f8` (investigator escalation 2026-12-13)  
**Status:** IN PROGRESS  
**Mandate:** investigator escalation B16.2 (preventative tier policy + pilot)

## CSF research evidence (2026-12-13)

| Test | Command | Result |
|------|---------|--------|
| Pilot 120G OOM | `sacct -j 26419888` | **OUT_OF_MEMORY** `0:125`, **28m22s**, MaxRSS **110491916K**, ReqMem **120G**, 1× l40s |
| 1×gpuL 480G | `sbatch --test-only -p gpuL -G 1 --mem=480G --wrap hostname` | **REJECTED** — max **128760 MiB** |
| 2×gpuL 240G | `sbatch --test-only -p gpuL -G 2 --mem=240G --wrap hostname` | **OK** |
| 2×gpuL 480G | same @ 480G | **REJECTED** — max **257520 MiB** |
| 4×gpuL 500G | `sbatch --test-only -p gpuL -G 4 --mem=500G --wrap hostname` | **OK** |
| gpuA 1×120G | `sbatch --test-only -p gpuA -G 1 --mem=120G --wrap hostname` | **OK** (same **~125G/GPU** cap per [nvidia_gpu_jobs.md](../CSF/nvidia_gpu_jobs.md)) |
| himem 512G | `sbatch --test-only -p himem --mem=512G --wrap hostname` | **OK** — **no GPU**; CPU ridge not approved without investigator |

**Conclusion:** Host RAM scales with **`-G N`** on gpuL (~125G×N Slurm cap). MIRAGE Train stays on notebook logic; second GPU is for **host RAM quota** on the 512G node. **Recommended production tier:** `gpuL_2gpu_240G`. Escalation to `gpuL_4gpu_500G` if ridge still OOMs; **himem** = BLOCKER for GPU gate unless investigator approves CPU path.

## Tasks

| ID | Task | Status |
|----|------|--------|
| T-B16.2-1 | Document CSF memory contracts | **PASS** (table above) |
| T-B16.2-2 | `slurm_resources.py` FAIL 1×gpuL + tier registry | **PASS** |
| T-B16.2-3 | `track_a_train.sbatch` `-G 2 --mem=240G` | **PASS** |
| T-B16.2-4 | Registry `train_resource_tier` + OOM history | **PASS** |
| T-B16.2-5 | `verify-runtime` offline WARN | **PASS** |
| T-B16.2-6 | Laptop pytest | **PASS** (7 passed `test_track_a_slurm_resources.py`) |
| T-B16.2-7 | CSF pilot `--array=0-0` | **SUBMITTED** job **26421326** (ReqMem **240G**, 2× l40s); **PENDING** `(QOSGrpGRES)` — `execute-experiment` polls 2026-12-13 ~18:48Z (checks 1–3, ~5m apart): still **PENDING** |
| T-B16.2-8 | Living docs + push | **PASS** commit **`6bd4973`** pushed |

## CSF jobs

| Date | Job | Outcome |
|------|-----|---------|
| 2026-12-13 | 26419888_0 | **OUT_OF_MEMORY** @ 120G (recorded pre-B16.2) |
| 2026-12-13 | 26421326 | **SUBMITTED** `gpuL` `-G 2` `--mem=240G`; **PENDING** `(QOSGrpGRES)` |
| 2026-12-13 ~18:48Z | 26421326_[0] | **PENDING** `0:0`, Elapsed **00:00:00**, ReqMem **240G**; `squeue` **(QOSGrpGRES)** |

**Monitor:** `ssh csf3 'sacct -j 26421326 --format=JobID,State,ExitCode,Elapsed,MaxRSS,ReqMem -P'`

## Verdict

**PARTIAL COMPLETE** — code/docs **PASS**; pilot **26421326** queued (not **COMPLETED**). **Not** M2/HG-2.