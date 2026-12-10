#!/bin/bash --login
# S2 production preprocess (T-024).
# sbatch -D ~/scratch/comp30030-mirage-ablation --export=ALL,BETA_VERSION=betas_fithrf_GLMdenoise_RR,NORM_SETTING=A scripts/csf/s2_preprocess.sbatch
# Optional: sbatch --dependency=afterok:<S1_ARRAY_JOBID> ...

#SBATCH -p serial
#SBATCH -n 1
#SBATCH -a 1-8%4
#SBATCH -t 1-0
#SBATCH -o runs/slurm-logs/s2-%A_%a.out
#SBATCH -J mirage_s2

set -euo pipefail
export PATH="${HOME}/.local/bin:${PATH}"
# shellcheck disable=SC1091
source "${HOME}/comp30030-mirage-ablation/scripts/csf/csf_conda_bootstrap.sh"
SCRATCH="${SCRATCH_ROOT:-${HOME}/scratch/comp30030-mirage-ablation}"
REPO="${HOME}/comp30030-mirage-ablation"
ENV="${SCRATCH}/envs/track_b"
BETA_VERSION="${BETA_VERSION:-betas_fithrf_GLMdenoise_RR}"
NORM_SETTING="${NORM_SETTING:-A}"

export MIRAGE_ABLATION_DATA_ROOT="${SCRATCH}/data"
export MIRAGE_ABLATION_RUNS_ROOT="${SCRATCH}/runs"

mkdir -p "${SCRATCH}/runs/slurm-logs"
cd "${SCRATCH}"
cd "${REPO}"
if ! git pull --ff-only; then
  echo "WARNING: git pull --ff-only failed; continuing with checkout tree" >&2
fi
# shellcheck disable=SC1091
source "$(conda info --base)/etc/profile.d/conda.sh"
conda activate "${ENV}"

python -m mirage_ablation.ingest.cli \
  --stage S2 \
  --manifest manifests/nsd_imagery_test_manifest_v1.json \
  --subject "${SLURM_ARRAY_TASK_ID}" \
  --beta-version "${BETA_VERSION}" \
  --norm-setting "${NORM_SETTING}" \
  --overwrite