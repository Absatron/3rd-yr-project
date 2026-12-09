#!/bin/bash --login
# T-004b: sync imagery v3 betas for all subjects in parallel on serial.
# Usage: sbatch -D ~/scratch/comp30030-mirage-ablation scripts/csf/sync_m1_imagery_array.sbatch

#SBATCH -p serial
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH -t 02:00:00
#SBATCH -a 1-8%8
#SBATCH -o slurm-m1-imag-array-%A_%a.out
#SBATCH -J mirage_imag_v3arr

set -euo pipefail
export PATH="${HOME}/.local/bin:${PATH}"
REPO="${SLURM_SUBMIT_DIR:-${HOME}/comp30030-mirage-ablation}"
cd "${REPO}"
export SUBJ
SUBJ=$(printf "%02d" "${SLURM_ARRAY_TASK_ID}")
export IMAGERY_BETA_VERSION="${IMAGERY_BETA_VERSION:-betas_fithrf_GLMdenoise_RR}"
bash scripts/csf/sync_m1_imagery_betas.sh