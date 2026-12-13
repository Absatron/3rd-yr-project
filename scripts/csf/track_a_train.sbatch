#!/bin/bash --login
# Track A TA.2 ridge training (one subject per array task)
# Submit: sbatch --array=0-3 -D ~/scratch/comp30030-mirage-ablation ~/comp30030-mirage-ablation/scripts/csf/track_a_train.sbatch

#SBATCH -p gpuL
#SBATCH --ntasks=1
#SBATCH -G 1
#SBATCH -t 2-0
#SBATCH -o runs/slurm-logs/track-a-train-%A_%a.out
#SBATCH -J track_a_train

set -euo pipefail
export PATH="${HOME}/.local/bin:${PATH}"
# shellcheck disable=SC1091
source "${HOME}/comp30030-mirage-ablation/scripts/csf/csf_conda_bootstrap.sh"

SCRATCH="${SCRATCH_ROOT:-${HOME}/scratch/comp30030-mirage-ablation}"
REPO="${HOME}/comp30030-mirage-ablation"
ENV="${SCRATCH}/envs/track_a"
SUBJECTS=(1 2 5 7)
SUBJ="${SUBJECTS[$SLURM_ARRAY_TASK_ID]}"

cd "${REPO}"
git pull --ff-only

export MIRAGE_ABLATION_DATA_ROOT="${SCRATCH}/data"
export MIRAGE_ABLATION_RUNS_ROOT="${SCRATCH}/runs"
export MIRAGE_ABLATION_SCRATCH_ROOT="${SCRATCH}"
export MIRAGE_ABLATION_HOME_REPO="${REPO}"

# shellcheck disable=SC1091
source "$(conda info --base)/etc/profile.d/conda.sh"
conda activate "${ENV}"

bash scripts/track_a_gate.sh --step preflight
bash scripts/track_a_gate.sh --step train --subject "${SUBJ}"

echo "track_a_train subj${SUBJ} complete $(date -Is)"