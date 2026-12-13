#!/usr/bin/env bash
# Track A gate environment contract — source before any Track A python/sbatch step (B16).
# Usage: source "${REPO_ROOT}/scripts/track_a_gate_env.sh"

_track_a_gate_env_dir="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" && pwd)"
REPO_ROOT="$(cd "${_track_a_gate_env_dir}/.." && pwd)"

SCRATCH_DEFAULT="${HOME}/scratch/comp30030-mirage-ablation"
export MIRAGE_ABLATION_SCRATCH_ROOT="${MIRAGE_ABLATION_SCRATCH_ROOT:-${SCRATCH_DEFAULT}}"
export MIRAGE_ABLATION_DATA_ROOT="${MIRAGE_ABLATION_DATA_ROOT:-${MIRAGE_ABLATION_SCRATCH_ROOT}/data}"
export MIRAGE_ABLATION_RUNS_ROOT="${MIRAGE_ABLATION_RUNS_ROOT:-${MIRAGE_ABLATION_SCRATCH_ROOT}/runs}"
export MIRAGE_ABLATION_HOME_REPO="${MIRAGE_ABLATION_HOME_REPO:-${REPO_ROOT}}"
export TRACK_A_ENV="${TRACK_A_ENV:-${MIRAGE_ABLATION_SCRATCH_ROOT}/envs/track_a}"

MIRAGE_SRC="${REPO_ROOT}/third_party/MIRAGE/src"
export PYTHONPATH="${REPO_ROOT}:${MIRAGE_SRC}${PYTHONPATH:+:${PYTHONPATH}}"

track_a_activate_env() {
  if [[ ! -d "${TRACK_A_ENV}" ]]; then
    echo "MISSING_ENV: Track A conda env not found at ${TRACK_A_ENV}" >&2
    echo "  Submit: sbatch -D \"\${HOME}/scratch/comp30030-mirage-ablation\" \"${REPO_ROOT}/scripts/csf/create_track_a_env.sbatch\"" >&2
    return 2
  fi
  if ! command -v conda >/dev/null 2>&1; then
    for bootstrap in \
      "${HOME}/miniforge3/etc/profile.d/conda.sh" \
      "${HOME}/comp30030-mirage-ablation/scripts/csf/csf_conda_bootstrap.sh"; do
      if [[ -f "${bootstrap}" ]]; then
        # shellcheck disable=SC1090
        source "${bootstrap}"
        break
      fi
    done
  fi
  # shellcheck disable=SC1091
  source "$(conda info --base)/etc/profile.d/conda.sh"
  conda activate "${TRACK_A_ENV}"
}