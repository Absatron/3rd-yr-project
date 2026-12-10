#!/bin/bash --login
# T-031 / T-031-M1: selective HF frozen weights to scratch (login-style I/O; no GPU)
# sbatch -D ~/scratch/comp30030-mirage-ablation scripts/csf/hf_selective_download.sbatch

#SBATCH -p serial
#SBATCH -n 1
#SBATCH -t 12:00:00
#SBATCH -o runs/slurm-logs/hf-%j.out
#SBATCH -J mirage_hf_sel

set -euo pipefail
export PATH="${HOME}/.local/bin:${PATH}"
# shellcheck disable=SC1091
source "${HOME}/comp30030-mirage-ablation/scripts/csf/csf_conda_bootstrap.sh"

SCRATCH="${SCRATCH_ROOT:-${HOME}/scratch/comp30030-mirage-ablation}"
REPO="${HOME}/comp30030-mirage-ablation"
ENV="${SCRATCH}/envs/track_b"

export MIRAGE_ABLATION_DATA_ROOT="${SCRATCH}/data"
export HF_HUB_CACHE="${SCRATCH}/data/frozen_weights/hf_hub_cache"
# Token remains in ~/.cache/huggingface — do not set HF_HOME.

mkdir -p "${SCRATCH}/runs/slurm-logs"
cd "${REPO}"
if ! git pull --ff-only; then
  echo "WARNING: git pull --ff-only failed; continuing with checkout tree" >&2
fi

# shellcheck disable=SC1091
source "$(conda info --base)/etc/profile.d/conda.sh"
conda activate "${ENV}"

python -c "import transformers" 2>/dev/null || pip install -r "${REPO}/requirements-track-b.txt"

HF_EXTRA_ARGS=()
if [[ "${HF_SKIP_DOWNLOAD:-0}" == "1" ]]; then
  HF_EXTRA_ARGS+=(--skip-download)
  echo "HF_SKIP_DOWNLOAD=1: probe + manifest only (scratch cache assumed complete)"
fi

python scripts/csf/hf_selective_download.py \
  --profiles s3_mirage s3_mindeye s3_clip \
  --verify-offline-clip \
  "${HF_EXTRA_ARGS[@]}"

python scripts/s0_populate_manifests.py --weights-manifest