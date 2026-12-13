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

REPO="${HOME}/comp30030-mirage-ablation"

cd "${REPO}"
git pull --ff-only

# shellcheck disable=SC1091
source "${REPO}/scripts/track_a_gate_env.sh"
# shellcheck disable=SC1091
source "$(conda info --base)/etc/profile.d/conda.sh"
track_a_activate_env

bash scripts/track_a_gate.sh --step materialise
bash scripts/track_a_gate.sh --step preflight

echo "track_a_materialise complete $(date -Is)"