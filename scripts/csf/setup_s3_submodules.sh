#!/usr/bin/env bash
# Symlink pinned Stable Cascade into MIRAGE src (T-030; safe to re-run).
set -euo pipefail
REPO="${1:-${HOME}/comp30030-mirage-ablation}"
SRC="${REPO}/third_party/MIRAGE/src"
LINK="${SRC}/StableCascade"
TARGET="${REPO}/third_party/StableCascade"
if [[ ! -d "${TARGET}" ]]; then
  echo "missing ${TARGET}" >&2
  exit 1
fi
if [[ -L "${LINK}" ]]; then
  exit 0
fi
if [[ -e "${LINK}" ]]; then
  echo "refusing to replace ${LINK}" >&2
  exit 1
fi
ln -sfn "${TARGET}" "${LINK}"