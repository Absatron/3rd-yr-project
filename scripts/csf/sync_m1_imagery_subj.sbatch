#!/bin/bash --login
# T-004b: sync one subject's NSD-Imagery v3 betas (small ~1.5GB each).
# Usage: sbatch --export=SUBJ=01 scripts/csf/sync_m1_imagery_subj.sbatch

#SBATCH -p serial
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH -t 02:00:00
#SBATCH -o slurm-m1-imagery-subj-%j.out
#SBATCH -J mirage_m1_imag

set -euo pipefail
export PATH="${HOME}/.local/bin:${PATH}"
REPO="${SLURM_SUBMIT_DIR:-${HOME}/comp30030-mirage-ablation}"
cd "${REPO}"
SUBJ="${SUBJ:?set SUBJ=01..08}"
export SUBJ
export IMAGERY_BETA_VERSION="${IMAGERY_BETA_VERSION:-betas_fithrf_GLMdenoise_RR}"
bash scripts/csf/sync_m1_imagery_betas.sh