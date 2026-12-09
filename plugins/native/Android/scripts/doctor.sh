#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
SOURCE_DIR="${REPO_ROOT}/skills"
TARGET_DIR="${CURSOR_SKILLS_DIR:-${HOME}/.cursor/skills}"
MARKER_FILE=".yc-android-skill-source"

has_sync_diff() {
  local source_path="$1"
  local target_path="$2"

  python3 - "$source_path" "$target_path" "$MARKER_FILE" <<'PY'
import filecmp
import os
import sys

source, target, marker = sys.argv[1:4]

def compare(left, right):
    left_names = set(os.listdir(left)) - {marker}
    right_names = set(os.listdir(right)) - {marker}
    if left_names != right_names:
        return True

    for name in left_names:
        left_path = os.path.join(left, name)
        right_path = os.path.join(right, name)
        if os.path.isdir(left_path) or os.path.isdir(right_path):
            if not os.path.isdir(left_path) or not os.path.isdir(right_path):
                return True
            if compare(left_path, right_path):
                return True
        elif not filecmp.cmp(left_path, right_path, shallow=False):
            return True
    return False

sys.exit(0 if compare(source, target) else 1)
PY
}

if [[ ! -d "${SOURCE_DIR}" ]]; then
  echo "ERROR: skills directory not found: ${SOURCE_DIR}" >&2
  exit 1
fi

if [[ -L "${TARGET_DIR}" ]]; then
  target_real="$(python3 -c 'import os, sys; print(os.path.realpath(sys.argv[1]))' "${TARGET_DIR}")"
  echo "CONFLICT: ${TARGET_DIR} is a top-level symlink to ${target_real}" >&2
  echo "Run ./Android/scripts/install.sh --replace-existing to replace it with a real directory and copy managed skills." >&2
  exit 1
fi

missing_count=0
conflict_count=0
ok_count=0
source_count=0

echo "Checking Cursor skills installation"
echo "Source: ${SOURCE_DIR}"
echo "Target: ${TARGET_DIR}"
echo

for skill_dir in "${SOURCE_DIR}"/*; do
  [[ -d "${skill_dir}" ]] || continue
  [[ -f "${skill_dir}/SKILL.md" ]] || continue

  source_count=$((source_count + 1))
  skill_name="$(basename "${skill_dir}")"
  target_path="${TARGET_DIR}/${skill_name}"

  if [[ -d "${target_path}" && -f "${target_path}/${MARKER_FILE}" ]]; then
    if has_sync_diff "${skill_dir}" "${target_path}"; then
      echo "STALE: ${skill_name} managed by this repository but not in sync"
      conflict_count=$((conflict_count + 1))
    else
      echo "OK: ${skill_name}"
      ok_count=$((ok_count + 1))
    fi
  elif [[ -e "${target_path}" ]]; then
    echo "CONFLICT: ${skill_name} exists but is not managed by this repository"
    conflict_count=$((conflict_count + 1))
  else
    echo "MISSING: ${skill_name}"
    missing_count=$((missing_count + 1))
  fi
done

echo
echo "Source skills: ${source_count}"
echo "Installed correctly: ${ok_count}"
echo "Missing: ${missing_count}"
echo "Stale or conflicts: ${conflict_count}"

if [[ "${source_count}" -eq 0 ]]; then
  echo "ERROR: no valid skills found under ${SOURCE_DIR}" >&2
  exit 1
fi

if [[ "${missing_count}" -gt 0 || "${conflict_count}" -gt 0 ]]; then
  echo "Doctor found installation issues. Run ./Android/scripts/install.sh, or use --replace-existing for same-name unmanaged skills." >&2
  exit 1
fi

echo "Doctor finished without installation issues."
