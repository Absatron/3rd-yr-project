#!/bin/bash --login
# Track A verify-runtime smoke (serial, <15 min) — required before TA.2+ gpuL submit (B16)
# Submit: sbatch -D ~/scratch/comp30030-mirage-ablation ~/comp30030-mirage-ablation/scripts/csf/track_a_smoke.sbatch

# R1 cells 5-8 load_nsd exceed serial 1-core ~5.3G RAM cap (CSF); himem allows consumable mem.
#SBATCH -p himem
#SBATCH --ntasks=1
#SBATCH --mem=16G
#SBATCH -t 0:30:00
#SBATCH -o runs/slurm-logs/track-a-smoke-%j.out
#SBATCH -J track_a_smoke

set -euo pipefail
export PATH="${HOME}/.local/bin:${PATH}"
# shellcheck disable=SC1091
source "${HOME}/comp30030-mirage-ablation/scripts/csf/csf_conda_bootstrap.sh"

REPO="${HOME}/comp30030-mirage-ablation"
cd "${REPO}"
git pull --ff-only

# shellcheck disable=SC1091
source "${REPO}/scripts/track_a_gate_env.sh"
track_a_activate_env

bash scripts/track_a_gate.sh --step smoke

echo "track_a_smoke complete $(date -Is)"