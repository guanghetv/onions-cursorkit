#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# Android 端目录（含 skills/ scripts/）
ANDROID_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
# nativeskills 仓库根（Android 的上级）
GIT_ROOT="$(git -C "${ANDROID_ROOT}" rev-parse --show-toplevel)"

if [[ ! -d "${GIT_ROOT}/.git" ]]; then
  echo "ERROR: git repository not found from ${ANDROID_ROOT}" >&2
  exit 1
fi

echo "Updating nativeskills repository (run from nativeskills root: ./Android/scripts/update.sh)"
git -C "${GIT_ROOT}" pull --ff-only "$@"

echo
echo "Syncing Cursor skill copies from ${ANDROID_ROOT}/skills"
"${SCRIPT_DIR}/install.sh"

echo
echo "Checking installation"
"${SCRIPT_DIR}/doctor.sh"
