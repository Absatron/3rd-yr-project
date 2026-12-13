#!/bin/bash --login
# Track A TA.4 reconstruction metrics (array over gate subjects)
# sbatch --array=0-3 -D ~/scratch/comp30030-mirage-ablation ~/comp30030-mirage-ablation/scripts/csf/track_a_eval.sbatch

#SBATCH -p gpuL
#SBATCH --ntasks=1
#SBATCH -G 1
#SBATCH -t 1-0
#SBATCH -o runs/slurm-logs/track-a-eval-%A_%a.out
#SBATCH -J track_a_eval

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

bash scripts/track_a_gate.sh --step verify-runtime
bash scripts/track_a_gate.sh --step eval --subject "${SUBJ}"

echo "track_a_eval subj${SUBJ} complete $(date -Is)"