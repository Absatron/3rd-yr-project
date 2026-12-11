#!/usr/bin/env bash
# Track A S12 reproduction gate driver (exec plan TA.1–TA.5)
# Usage: bash scripts/track_a_gate.sh --step verify-env

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${REPO_ROOT}"

STEP=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --step)
      STEP="${2:-}"
      shift 2
      ;;
    -h|--help)
      echo "Usage: bash scripts/track_a_gate.sh --step verify-env"
      exit 0
      ;;
    *)
      echo "Unknown argument: $1" >&2
      exit 2
      ;;
  esac
done

if [[ "${STEP}" != "verify-env" ]]; then
  echo "track_a_gate: --step must be verify-env (TA.2+ notebook steps not implemented in B8 scaffold)" >&2
  exit 2
fi

LOG_DIR="${REPO_ROOT}/runs/track_a_gate"
mkdir -p "${LOG_DIR}"
RUN_ID="verify-env-$(date -u +%Y%m%dT%H%M%SZ)"
LOG_FILE="${LOG_DIR}/${RUN_ID}.log"
exec > >(tee -a "${LOG_FILE}") 2>&1

echo "=== Track A gate verify-env ${RUN_ID} ==="
echo "repo=${REPO_ROOT}"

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

# Resolve track_a env: CSF scratch default, overridable for laptop smoke tests
SCRATCH_DEFAULT="${HOME}/scratch/comp30030-mirage-ablation"
TRACK_A_ENV="${TRACK_A_ENV:-${SCRATCH_DEFAULT}/envs/track_a}"

if [[ ! -d "${TRACK_A_ENV}" ]]; then
  echo "MISSING_ENV: Track A conda env not found at ${TRACK_A_ENV}"
  echo "  On CSF: sbatch -D ~/scratch/comp30030-mirage-ablation ~/comp30030-mirage-ablation/scripts/csf/create_track_a_env.sbatch"
  echo "  Then re-run: bash scripts/track_a_gate.sh --step verify-env"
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

if ! command -v conda >/dev/null 2>&1; then
  echo "FAIL: conda not available to activate ${TRACK_A_ENV}"
  exit 1
fi

# shellcheck disable=SC1091
source "$(conda info --base)/etc/profile.d/conda.sh"
conda activate "${TRACK_A_ENV}"

LOCK="${REPO_ROOT}/configs/environments/track_a.lock"
python3 - <<'PY'
import re
import subprocess
import sys
from pathlib import Path

lock = Path("configs/environments/track_a.lock").read_text()
pins = {}
for line in lock.splitlines():
    m = re.match(r"^#\s*([A-Za-z0-9_.+-]+)==(.+)$", line.strip())
    if m:
        pins[m.group(1).lower()] = m.group(2)

if not pins:
    print("WARN: track_a.lock not frozen yet; skipping pip pin matrix (run create_track_a_env.sbatch)")
    sys.exit(0)

def pkg_version(name: str) -> str:
    try:
        out = subprocess.check_output(
            [sys.executable, "-m", "pip", "show", name],
            text=True,
            stderr=subprocess.DEVNULL,
        )
    except subprocess.CalledProcessError:
        return ""
    for line in out.splitlines():
        if line.startswith("Version:"):
            return line.split(":", 1)[1].strip()
    return ""

fail = False
for name, want in sorted(pins.items()):
    got = pkg_version(name)
    if not got:
        print(f"FAIL: package {name} not installed in track_a env")
        fail = True
        continue
    if got != want:
        print(f"FAIL: {name} want=={want} got=={got}")
        fail = True
    else:
        print(f"OK: {name}=={got}")
if fail:
    sys.exit(1)
PY

python3 - <<'PY'
import sys
mods = ["torch", "h5py", "nibabel", "pandas", "diffusers"]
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