#!/usr/bin/env bash
# Track A S12 reproduction gate driver (exec plan TA.1–TA.5)
# Usage: bash scripts/track_a_gate.sh --step {verify-env|materialise|preflight|train|inference|eval|aggregate-metrics|gate}

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${REPO_ROOT}"
# scripts/track_a_papermill.py lives under scripts/; repo root must be on PYTHONPATH (not pip-installed in track_a env).
export PYTHONPATH="${REPO_ROOT}${PYTHONPATH:+:${PYTHONPATH}}"

STEP=""
SUBJECT=""
DRY_RUN=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --step)
      STEP="${2:-}"
      shift 2
      ;;
    --subject)
      SUBJECT="${2:-}"
      shift 2
      ;;
    --dry-run)
      DRY_RUN="1"
      shift
      ;;
    -h|--help)
      echo "Usage: bash scripts/track_a_gate.sh --step <verify-env|materialise|preflight|train|inference|eval|aggregate-metrics|gate> [--subject N] [--dry-run]"
      exit 0
      ;;
    *)
      echo "Unknown argument: $1" >&2
      exit 2
      ;;
  esac
done

if [[ -z "${STEP}" ]]; then
  echo "track_a_gate: --step required" >&2
  exit 2
fi

LOG_DIR="${REPO_ROOT}/runs/track_a_gate"
mkdir -p "${LOG_DIR}"
RUN_ID="${STEP}-$(date -u +%Y%m%dT%H%M%SZ)"
LOG_FILE="${LOG_DIR}/${RUN_ID}.log"
exec > >(tee -a "${LOG_FILE}") 2>&1

echo "=== Track A gate ${STEP} ${RUN_ID} ==="
echo "repo=${REPO_ROOT}"

SCRATCH_DEFAULT="${HOME}/scratch/comp30030-mirage-ablation"
TRACK_A_ENV="${TRACK_A_ENV:-${SCRATCH_DEFAULT}/envs/track_a}"
export MIRAGE_ABLATION_DATA_ROOT="${MIRAGE_ABLATION_DATA_ROOT:-${SCRATCH_DEFAULT}/data}"
export MIRAGE_ABLATION_SCRATCH_ROOT="${MIRAGE_ABLATION_SCRATCH_ROOT:-${SCRATCH_DEFAULT}}"
export MIRAGE_ABLATION_HOME_REPO="${MIRAGE_ABLATION_HOME_REPO:-${REPO_ROOT}}"

_activate_track_a_env() {
  if [[ ! -d "${TRACK_A_ENV}" ]]; then
    echo "MISSING_ENV: Track A conda env not found at ${TRACK_A_ENV}"
    exit 2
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

if [[ "${STEP}" == "verify-env" ]]; then
  EXPECTED_COMMIT="$(python3 - <<'PY'
import json
from pathlib import Path
p = Path("track_a/VENDORED.json")
print(json.loads(p.read_text())["mirage_fork_commit"])
PY
)"

  ACTUAL_COMMIT="$(git -C "${REPO_ROOT}/third_party/MIRAGE" rev-parse HEAD 2>/dev/null || true)"
  if [[ -z "${ACTUAL_COMMIT}" ]]; then
    echo "FAIL: third_party/MIRAGE submodule missing; run git submodule update --init"
    exit 1
  fi
  if [[ "${ACTUAL_COMMIT}" != "${EXPECTED_COMMIT}" ]]; then
    echo "FAIL: mirage_fork_commit mismatch"
    echo "  expected: ${EXPECTED_COMMIT}"
    echo "  actual:   ${ACTUAL_COMMIT}"
    exit 1
  fi
  echo "OK: mirage_fork_commit ${ACTUAL_COMMIT}"

  python3 - <<'PY'
import hashlib
import json
import sys
from pathlib import Path

repo = Path(".")
manifest = json.loads((repo / "track_a/VENDORED.json").read_text())
for nb in manifest["notebooks"]:
    path = repo / nb["dest"]
    if not path.is_file():
        print(f"FAIL: missing vendored notebook {nb['dest']}", file=sys.stderr)
        sys.exit(1)
    h = hashlib.sha256(path.read_bytes()).hexdigest()
    if h != nb["sha256"]:
        print(f"FAIL: sha256 drift on {nb['dest']}", file=sys.stderr)
        sys.exit(1)
print("OK: vendored notebook sha256 matches VENDORED.json")
PY

  PATHS_FILE="${REPO_ROOT}/configs/track_a/paths.yaml"
  if [[ ! -f "${PATHS_FILE}" ]]; then
    echo "FAIL: missing ${PATHS_FILE}"
    exit 1
  fi
  echo "OK: configs/track_a/paths.yaml present"

  _activate_track_a_env
  python3 "${REPO_ROOT}/scripts/track_a_lock_verify.py"

  python3 - <<'PY'
import sys
mods = ["torch", "h5py", "nibabel", "pandas", "diffusers", "papermill"]
for m in mods:
    try:
        __import__(m)
    except ImportError as e:
        print(f"FAIL: import {m}: {e}", file=sys.stderr)
        sys.exit(1)
print("OK: core import probe (torch, h5py, nibabel, pandas, diffusers)")
PY

  if command -v nvidia-smi >/dev/null 2>&1; then
    if nvidia-smi -L | grep -q GPU; then
      echo "OK: GPU visible via nvidia-smi"
    else
      echo "WARN: nvidia-smi present but no GPU listed (login node?)"
    fi
  else
    echo "WARN: nvidia-smi not found (expected on Mac laptop; required on CSF GPU steps TA.3+)"
  fi

  python3 - <<'PY'
import json
from datetime import datetime, timezone
from pathlib import Path

record = {
    "step": "verify-env",
    "status": "pass",
    "mirage_fork_commit": json.loads(Path("track_a/VENDORED.json").read_text())["mirage_fork_commit"],
    "log": str(Path("runs/track_a_gate").resolve()),
    "finished_at": datetime.now(timezone.utc).isoformat(),
}
out = Path("runs/track_a_gate/verify_env_latest.json")
out.write_text(json.dumps(record, indent=2) + "\n")
print(f"Wrote {out}")
PY

  echo "=== verify-env PASS ==="
  exit 0
fi

if [[ "${STEP}" == "materialise" ]]; then
  _activate_track_a_env
  python3 -m mirage_ablation.track_a materialise
  exit $?
fi

if [[ "${STEP}" == "preflight" ]]; then
  python3 -m mirage_ablation.track_a preflight
  exit $?
fi

if [[ "${STEP}" == "aggregate-metrics" ]]; then
  _activate_track_a_env
  if [[ -n "${SUBJECT}" ]]; then
    python3 -m mirage_ablation.track_a.metrics_aggregate --config configs/track_a/gate_run.yaml --subject "${SUBJECT}"
  else
    python3 -m mirage_ablation.track_a.metrics_aggregate --config configs/track_a/gate_run.yaml
  fi
  exit $?
fi

if [[ "${STEP}" == "gate" ]]; then
  METRICS_DIR="$(python3 - <<'PY'
from mirage_ablation.track_a.paths import load_track_a_paths
p = load_track_a_paths()
print(p.reproduction_gate_root / "metrics")
PY
)"
  python3 -m evaluation.reproduction_gate --track A --input "${METRICS_DIR}"
  exit $?
fi

if [[ "${STEP}" =~ ^(train|inference|eval)$ ]]; then
  if [[ -z "${SUBJECT}" ]]; then
    echo "track_a_gate: --step ${STEP} requires --subject" >&2
    exit 2
  fi
  _activate_track_a_env
  EXTRA=()
  if [[ -n "${DRY_RUN}" ]]; then
    EXTRA+=(--dry-run)
  fi
  python3 "${REPO_ROOT}/scripts/track_a_papermill.py" "${STEP}" --subject "${SUBJECT}" "${EXTRA[@]}"
  exit $?
fi

echo "track_a_gate: unknown --step ${STEP}" >&2
exit 2