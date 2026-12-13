#!/bin/bash --login
# Materialise scratch data/mirage_dataset from Track B S1–S4 (B15 / TA.2 preflight)
# Submit: sbatch -D ~/scratch/comp30030-mirage-ablation ~/comp30030-mirage-ablation/scripts/csf/track_a_materialise.sbatch

#SBATCH -p serial
#SBATCH --ntasks=1
#SBATCH -t 2:00:00
#SBATCH -o runs/slurm-logs/track-a-materialise-%j.out
#SBATCH -J track_a_mat

set -euo pipefail
export PATH="${HOME}/.local/bin:${PATH}"
# shellcheck disable=SC1091
source "${HOME}/comp30030-mirage-ablation/scripts/csf/csf_conda_bootstrap.sh"

SCRATCH="${SCRATCH_ROOT:-${HOME}/scratch/comp30030-mirage-ablation}"
REPO="${HOME}/comp30030-mirage-ablation"
ENV="${SCRATCH}/envs/track_a"

cd "${REPO}"
git pull --ff-only

export MIRAGE_ABLATION_DATA_ROOT="${SCRATCH}/data"
export MIRAGE_ABLATION_RUNS_ROOT="${SCRATCH}/runs"
export MIRAGE_ABLATION_SCRATCH_ROOT="${SCRATCH}"
export MIRAGE_ABLATION_HOME_REPO="${REPO}"
export MIRAGE_ABLATION_REPO="${REPO}"

# shellcheck disable=SC1091
source "$(conda info --base)/etc/profile.d/conda.sh"
conda activate "${ENV}"

bash scripts/track_a_gate.sh --step materialise
bash scripts/track_a_gate.sh --step preflight

echo "track_a_materialise complete $(date -Is)"