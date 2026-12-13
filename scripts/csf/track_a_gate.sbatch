#!/bin/bash --login
# Track A TA.5 gate decision (CPU)
# sbatch -D ~/scratch/comp30030-mirage-ablation ~/comp30030-mirage-ablation/scripts/csf/track_a_gate.sbatch

#SBATCH -p serial
#SBATCH --ntasks=1
#SBATCH -t 0:30:00
#SBATCH -o runs/slurm-logs/track-a-gate-%j.out
#SBATCH -J track_a_gate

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

bash scripts/track_a_gate.sh --step aggregate-metrics
bash scripts/track_a_gate.sh --step gate

echo "track_a_gate TA.5 complete $(date -Is)"