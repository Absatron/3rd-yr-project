#!/bin/bash --login
# Create Track A conda env on scratch (MIRAGE notebook fidelity) and freeze packages.
# Submit: sbatch -D ~/scratch/comp30030-mirage-ablation ~/comp30030-mirage-ablation/scripts/csf/create_track_a_env.sbatch
# After COMPLETED: commit configs/environments/track_a.lock from repo home clone.

#SBATCH -p serial
#SBATCH --ntasks=1
#SBATCH -t 6:00:00
#SBATCH -o runs/slurm-logs/create-track-a-env-%j.out
#SBATCH -J track_a_env

set -euo pipefail
export PATH="${HOME}/.local/bin:${PATH}"
# shellcheck disable=SC1091
source "${HOME}/comp30030-mirage-ablation/scripts/csf/csf_conda_bootstrap.sh"
SCRATCH="${SCRATCH_ROOT:-${HOME}/scratch/comp30030-mirage-ablation}"
REPO="${HOME}/comp30030-mirage-ablation"
ENV="${SCRATCH}/envs/track_a"

mkdir -p "${SCRATCH}/runs/slurm-logs" "${SCRATCH}/runs/env"
cd "${REPO}"
git pull --ff-only

EXPECTED_MIRAGE_COMMIT="$(python3 -c 'import json; print(json.load(open("track_a/VENDORED.json"))["mirage_fork_commit"])')"
ACTUAL_MIRAGE_COMMIT="$(git -C third_party/MIRAGE rev-parse HEAD)"
if [[ "${ACTUAL_MIRAGE_COMMIT}" != "${EXPECTED_MIRAGE_COMMIT}" ]]; then
  echo "FAIL: third_party/MIRAGE @ ${ACTUAL_MIRAGE_COMMIT} != vendored ${EXPECTED_MIRAGE_COMMIT}"
  exit 1
fi

if [[ ! -d "${ENV}" ]]; then
  conda create -y -p "${ENV}" python=3.10
fi
# shellcheck disable=SC1091
source "$(conda info --base)/etc/profile.d/conda.sh"
conda activate "${ENV}"

python --version
pip install --upgrade pip
pip install "numpy>=1.23.2,<2"
# GPU / torch tranche first (xformers needs pinned torch — MIRAGE src/setup.sh)
pip install -r "${REPO}/requirements-track-a-gpu.txt"
# CLIP setup.py imports pkg_resources; conda-forge setuptools 84+ no longer exposes it
pip install 'setuptools<81'
pip install --no-deps --no-build-isolation "git+https://github.com/openai/CLIP.git@a1d071733d7111c9c014f024669f959182114e33"
pip install -r "${REPO}/requirements-track-a.txt"

pip freeze > "${SCRATCH}/runs/env/track_a.freeze.txt"
{
  echo "# Track A freeze from create_track_a_env.sbatch $(date -Is)"
  echo "# MIRAGE @ ${EXPECTED_MIRAGE_COMMIT}"
  cat "${SCRATCH}/runs/env/track_a.freeze.txt"
} > "${REPO}/configs/environments/track_a.lock"

python -c "import torch; print('torch', torch.__version__, 'cuda', torch.cuda.is_available())"
python -c "import h5py, nibabel, pandas, diffusers, transformers, papermill; print('import_probe_ok')"

echo "Track A env ready at ${ENV} $(date -Is)"