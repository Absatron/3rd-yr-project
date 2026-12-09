#!/bin/bash --login
# T-004b: sync perception v3 betas for all subjects in parallel on serial (I/O-bound S3).
# Usage: sbatch -D ~/scratch/comp30030-mirage-ablation scripts/csf/sync_m1_perception_array.sbatch
# Optional: sbatch --export=ALL,BETA_VERSION=betas_fithrf_GLMdenoise_RR ...

#SBATCH -p serial
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH -t 24:00:00
#SBATCH -a 1-8%8
#SBATCH -o slurm-m1-perc-array-%A_%a.out
#SBATCH -J mirage_m1_v3arr

set -euo pipefail
REPO="${SLURM_SUBMIT_DIR:-${HOME}/comp30030-mirage-ablation}"
export SUBJ
SUBJ=$(printf "%02d" "${SLURM_ARRAY_TASK_ID}")
export BETA_VERSION="${BETA_VERSION:-betas_fithrf_GLMdenoise_RR}"
bash "${REPO}/scripts/csf/sync_m1_perception_sync.sh"