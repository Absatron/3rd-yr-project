#!/usr/bin/env bash
# M1 ROI masks (nsdgeneral.nii.gz + siblings) — one subject. Env: SUBJ.
# Not included in T-004b perception beta sync (nsddata_betas/...).
set -euo pipefail

export PATH="${HOME}/.local/bin:${PATH}"
export AWS_MAX_ATTEMPTS="${AWS_MAX_ATTEMPTS:-15}"
export AWS_RETRY_MODE="${AWS_RETRY_MODE:-adaptive}"
SCRATCH="${SCRATCH_ROOT:-${HOME}/scratch/comp30030-mirage-ablation}"
SUBJ="${SUBJ:?set SUBJ=01..08}"

DEST="${SCRATCH}/data/raw/nsd/ppdata/subj${SUBJ}/func1pt8mm/roi"
mkdir -p "${DEST}"

S3_SRC="s3://natural-scenes-dataset/nsddata/ppdata/subj${SUBJ}/func1pt8mm/roi/"

max_passes=3
for pass in $(seq 1 "${max_passes}"); do
  echo "aws s3 sync pass ${pass}/${max_passes} ROI subj${SUBJ} $(date -Is)"
  if aws s3 sync --delete --no-sign-request "${S3_SRC}" "${DEST}/"; then
    break
  fi
  if [[ "${pass}" -eq "${max_passes}" ]]; then
    echo "ROI sync failed after ${max_passes} passes" >&2
    exit 1
  fi
  sleep 30
done

if [[ ! -f "${DEST}/nsdgeneral.nii.gz" ]]; then
  echo "missing required ROI file: ${DEST}/nsdgeneral.nii.gz" >&2
  exit 1
fi

echo "M1 ROI sync subj${SUBJ} done $(date -Is)"