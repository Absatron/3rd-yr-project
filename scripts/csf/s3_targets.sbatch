#!/bin/bash --login
# S3 production target encoding (T-036): one Slurm array task per head.
# Submit from scratch:
#   sbatch -D ~/scratch/comp30030-mirage-ablation ~/comp30030-mirage-ablation/scripts/csf/s3_targets.sbatch

#SBATCH -p gpuL
#SBATCH -G 1
#SBATCH -n 8
#SBATCH -t 2-0
#SBATCH --array=0-3
#SBATCH -o runs/slurm-logs/s3-%A_%a.out
#SBATCH -J s3_targets

set -euo pipefail
export PATH="${HOME}/.local/bin:${PATH}"
# shellcheck disable=SC1091
source "${HOME}/comp30030-mirage-ablation/scripts/csf/csf_conda_bootstrap.sh"

SCRATCH="${SCRATCH_ROOT:-${HOME}/scratch/comp30030-mirage-ablation}"
REPO="${HOME}/comp30030-mirage-ablation"
ENV="${SCRATCH}/envs/track_b"
HEADS=(image_cls text retrieval_hidden vdvae)
HEAD="${HEADS[$SLURM_ARRAY_TASK_ID]}"

export MIRAGE_ABLATION_DATA_ROOT="${SCRATCH}/data"
export MIRAGE_ABLATION_RUNS_ROOT="${SCRATCH}/runs"
export HF_HUB_OFFLINE=1
export HF_HUB_CACHE="${SCRATCH}/data/frozen_weights/hf_hub_cache"

mkdir -p "${SCRATCH}/runs/slurm-logs"
cd "${REPO}"
_manifest_stashed=0
if [[ -n "$(git status --porcelain -- manifests/model_weights_manifest.json)" ]]; then
  git stash push -m "s3_targets: preserve CSF weights manifest" -- manifests/model_weights_manifest.json
  _manifest_stashed=1
fi
for _f in mirage_ablation/mirage_compat/embedders.py configs/environments/track_b.lock; do
  if [[ -n "$(git status --porcelain -- "${_f}")" ]]; then
    git checkout -- "${_f}"
  fi
done
if ! git pull --ff-only; then
  echo "WARNING: git pull --ff-only failed; continuing with checkout tree" >&2
fi
if [[ "${_manifest_stashed}" -eq 1 ]]; then
  if ! git stash pop; then
    echo "WARNING: stash pop for model_weights_manifest failed; CSF manifest may need manual restore" >&2
  fi
fi
git submodule update --init third_party/MIRAGE third_party/StableCascade
bash "${REPO}/scripts/csf/setup_s3_submodules.sh"

# shellcheck disable=SC1091
source "$(conda info --base)/etc/profile.d/conda.sh"
conda activate "${ENV}"

python -m mirage_ablation.targets.cli \
  --stage S3 \
  --train-only \
  --head "${HEAD}" \
  --resume \
  --determinism-probe