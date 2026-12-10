#!/bin/bash --login
# M1 ROI masks for all subjects (fast I/O; required before T-014 production S1).
# T-004b perception sync does NOT cover nsddata/ppdata/.../func1pt8mm/roi/.
# Usage: sbatch -D ~/scratch/comp30030-mirage-ablation ~/comp30030-mirage-ablation/scripts/csf/sync_m1_roi_array.sbatch

#SBATCH -p serial
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH -t 01:00:00
#SBATCH -a 1-8%8
#SBATCH -o slurm-m1-roi-array-%A_%a.out
#SBATCH -J mirage_m1_roiarr

set -euo pipefail
REPO="${HOME}/comp30030-mirage-ablation"
export SUBJ
SUBJ=$(printf "%02d" "${SLURM_ARRAY_TASK_ID}")
bash "${REPO}/scripts/csf/sync_m1_roi.sh"