#!/bin/bash --login
# M1 Tier-3: sync one subject's NSD perception betas to scratch (large I/O).
# Production path (D1): betas_fithrf_GLMdenoise_RR — parameterize via T-004b (implementation plan).
# Legacy script target: betas_fithrf (v2 on scratch until v3 re-sync).
# Usage: sbatch --export=SUBJ=01,BETA_VERSION=betas_fithrf_GLMdenoise_RR sync_m1_perception_subj.sbatch

# I/O-bound S3 sync; serial queue starts much faster than multicore on CSF3.
#SBATCH -p serial
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH -t 24:00:00
#SBATCH -o slurm-m1-subj-%j.out
#SBATCH -J mirage_m1_beta

set -euo pipefail
REPO="${SLURM_SUBMIT_DIR:-${HOME}/comp30030-mirage-ablation}"
export BETA_VERSION="${BETA_VERSION:-betas_fithrf_GLMdenoise_RR}"
bash "${REPO}/scripts/csf/sync_m1_perception_sync.sh"