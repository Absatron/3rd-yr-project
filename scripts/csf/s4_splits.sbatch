#!/bin/bash --login
# S4 production splits + leakage checklist (T-044).
# Submit from scratch:
#   sbatch -D ~/scratch/comp30030-mirage-ablation ~/comp30030-mirage-ablation/scripts/csf/s4_splits.sbatch

#SBATCH -p serial
#SBATCH --ntasks=1
#SBATCH -t 1:00:00
#SBATCH -o runs/slurm-logs/s4-%j.out
#SBATCH -J s4_splits

set -euo pipefail
export PATH="${HOME}/.local/bin:${PATH}"
# shellcheck disable=SC1091
source "${HOME}/comp30030-mirage-ablation/scripts/csf/csf_conda_bootstrap.sh"

SCRATCH="${SCRATCH_ROOT:-${HOME}/scratch/comp30030-mirage-ablation}"
REPO="${HOME}/comp30030-mirage-ablation"
ENV="${SCRATCH}/envs/track_b"

export MIRAGE_ABLATION_DATA_ROOT="${SCRATCH}/data"
export MIRAGE_ABLATION_RUNS_ROOT="${SCRATCH}/runs"
export BETA_VERSION="betas_fithrf_GLMdenoise_RR"

mkdir -p "${SCRATCH}/runs/slurm-logs"
cd "${REPO}"
git pull
# shellcheck disable=SC1091
source "$(conda info --base)/etc/profile.d/conda.sh"
conda activate "${ENV}"

RUN_ID="$(date +%Y%m%d)-s4-production"
RUN_DIR="${SCRATCH}/runs/${RUN_ID}"
mkdir -p "${RUN_DIR}"

python -m mirage_ablation.splits.cli --setting A --overwrite

set +e
python -m mirage_ablation.splits.cli --setting B
B_EXIT=$?
set -e
if [[ "${B_EXIT}" -ne 0 && "${B_EXIT}" -ne 2 ]]; then
  echo "Setting B CLI failed with unexpected exit ${B_EXIT}" >&2
  exit 1
fi
echo "Setting B exit ${B_EXIT} (2 expected while B11 open)"

python -m pytest tests/unit -q --junitxml="${RUN_DIR}/pytest.xml"

python scripts/preflight.py --leakage-checklist --setting A

# Copy HG-1 artefacts into repo runs/ (small provenance only).
REPO_RUNS="${REPO}/runs/${RUN_ID}"
mkdir -p "${REPO_RUNS}"
cp -f "${RUN_DIR}/pytest.xml" "${REPO_RUNS}/" || true
CHECKLIST=$(find "${SCRATCH}/runs" -name leakage_checklist.json -path "*hg1-leakage*" | sort | tail -1)
if [[ -n "${CHECKLIST}" && -f "${CHECKLIST}" ]]; then
  cp -f "${CHECKLIST}" "${REPO_RUNS}/leakage_checklist.json"
fi

MANIFEST_SHA=$(python - <<'PY'
import hashlib
from pathlib import Path
p = Path("manifests/nsd_imagery_test_manifest_v1.json")
print(hashlib.sha256(p.read_bytes()).hexdigest()[:12])
PY
)
SPLIT_META="${SCRATCH}/data/processed/splits/${MANIFEST_SHA}/setting_a/split_meta.json"
if [[ -f "${SPLIT_META}" ]]; then
  cp -f "${SPLIT_META}" "${REPO_RUNS}/split_meta.json"
fi

echo "S4 production complete → ${RUN_DIR}"