#!/bin/bash --login
# M1 Tier-1: sync one subject's NSD ROI masks to scratch (tiny; I/O-bound).
# Usage: sbatch -D ~/scratch/comp30030-mirage-ablation --export=SUBJ=02 ~/comp30030-mirage-ablation/scripts/csf/sync_m1_roi_subj.sbatch

#SBATCH -p serial
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH -t 01:00:00
#SBATCH -o slurm-m1-roi-subj-%j.out
#SBATCH -J mirage_m1_roi

set -euo pipefail
REPO="${SLURM_SUBMIT_DIR:-${HOME}/comp30030-mirage-ablation}"
bash "${REPO}/scripts/csf/sync_m1_roi.sh"