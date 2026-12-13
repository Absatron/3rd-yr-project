#!/bin/bash --login
# Track A TA.2 ridge training (one subject per array task)
# MIRAGE paper ~512 GB host RAM; CSF Slurm caps host RAM at ~125 GB/GPU (nvidia_gpu_jobs.md).
# Pilot 26419888 OOM @ 1×gpuL --mem=120G (MaxRSS ~110GB). B16.2: 2×GPU + --mem=240G unlocks ~250G/job.
# registry: tracks.A.gate_readiness.train_resource_tier: gpuL_2gpu_240G
# Submit: sbatch --array=0-3 -D ~/scratch/comp30030-mirage-ablation ~/comp30030-mirage-ablation/scripts/csf/track_a_train.sbatch
# Pilot only: sbatch --array=0-0 -D ~/scratch/comp30030-mirage-ablation …/track_a_train.sbatch

#SBATCH -p gpuL
#SBATCH --mem=240G
#SBATCH --ntasks=1
#SBATCH -G 2
#SBATCH -t 2-0
#SBATCH -o runs/slurm-logs/track-a-train-%A_%a.out
#SBATCH -J track_a_train

set -euo pipefail
export PATH="${HOME}/.local/bin:${PATH}"
# shellcheck disable=SC1091
source "${HOME}/comp30030-mirage-ablation/scripts/csf/csf_conda_bootstrap.sh"

SCRATCH="${SCRATCH_ROOT:-${HOME}/scratch/comp30030-mirage-ablation}"
REPO="${HOME}/comp30030-mirage-ablation"
SUBJECTS=(1 2 5 7)
SUBJ="${SUBJECTS[$SLURM_ARRAY_TASK_ID]}"

cd "${REPO}"
git pull --ff-only

# shellcheck disable=SC1091
source "${REPO}/scripts/track_a_gate_env.sh"
# shellcheck disable=SC1091
source "$(conda info --base)/etc/profile.d/conda.sh"
track_a_activate_env

python3 -m mirage_ablation.track_a.slurm_resources --require train
bash scripts/track_a_gate.sh --step verify-runtime
bash scripts/track_a_gate.sh --step preflight
bash scripts/track_a_gate.sh --step train --subject "${SUBJ}"

echo "track_a_train subj${SUBJ} complete $(date -Is)"