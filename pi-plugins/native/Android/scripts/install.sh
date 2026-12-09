#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
SOURCE_DIR="${REPO_ROOT}/skills"
TARGET_DIR="${CURSOR_SKILLS_DIR:-${HOME}/.cursor/skills}"
REPLACE_EXISTING=false
MARKER_FILE=".yc-android-skill-source"

usage() {
  cat <<'EOF'
Usage: ./Android/scripts/install.sh [--replace-existing]

Run from the nativeskills repository root (script path stays under Android/scripts/).

Options:
  --replace-existing  Delete existing conflicting same-name skills, then copy from this repository.
  -h, --help          Show this help.
EOF
}

while [[ "$#" -gt 0 ]]; do
  case "$1" in
    --replace-existing)
      REPLACE_EXISTING=true
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "ERROR: unknown option: $1" >&2
      usage >&2
      exit 1
      ;;
  esac
  shift
done

sync_skill() {
  local skill_dir="$2"
  local skill_name="$3"
  local target_path="$1"

  mkdir -p "${target_path}"
  rsync -a --delete --exclude "${MARKER_FILE}" "${skill_dir}/" "${target_path}/"
  {
    echo "repo=${REPO_ROOT}"
    echo "source=${skill_dir}"
    echo "synced_at=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  } > "${target_path}/${MARKER_FILE}"
}

resolve_path() {
  python3 -c 'import os, sys; print(os.path.realpath(sys.argv[1]))' "$1"
}

if [[ ! -d "${SOURCE_DIR}" ]]; then
  echo "ERROR: skills directory not found: ${SOURCE_DIR}" >&2
  exit 1
fi

source_real="$(resolve_path "${SOURCE_DIR}")"

if [[ -L "${TARGET_DIR}" ]]; then
  target_real="$(resolve_path "${TARGET_DIR}")"
  if [[ "${REPLACE_EXISTING}" != "true" ]]; then
    echo "CONFLICT: ${TARGET_DIR} is a symlink to ${target_real}" >&2
    echo "Re-run with --replace-existing to replace the top-level symlink with a real directory." >&2
    exit 1
  fi

  rm "${TARGET_DIR}"
  mkdir -p "${TARGET_DIR}"
  echo "REPLACED TOP-LEVEL SYMLINK: ${TARGET_DIR} (was ${target_real})"
elif [[ -e "${TARGET_DIR}" && ! -d "${TARGET_DIR}" ]]; then
  echo "ERROR: ${TARGET_DIR} exists but is not a directory" >&2
  exit 1
elif [[ -d "${TARGET_DIR}" && "$(resolve_path "${TARGET_DIR}")" == "${source_real}" ]]; then
  echo "ERROR: target directory resolves to source directory: ${TARGET_DIR}" >&2
  exit 1
fi

mkdir -p "${TARGET_DIR}"

created_count=0
synced_count=0
conflict_count=0
replaced_count=0
source_count=0

for skill_dir in "${SOURCE_DIR}"/*; do
  [[ -d "${skill_dir}" ]] || continue
  [[ -f "${skill_dir}/SKILL.md" ]] || continue

  source_count=$((source_count + 1))
  skill_name="$(basename "${skill_dir}")"
  target_path="${TARGET_DIR}/${skill_name}"

  if [[ -d "${target_path}" && -f "${target_path}/${MARKER_FILE}" ]]; then
    sync_skill "${target_path}" "${skill_dir}" "${skill_name}"
    echo "SYNCED: ${skill_name}"
    synced_count=$((synced_count + 1))
  elif [[ -e "${target_path}" || -L "${target_path}" ]]; then
    if [[ "${REPLACE_EXISTING}" == "true" ]]; then
      rm -rf "${target_path}"
      sync_skill "${target_path}" "${skill_dir}" "${skill_name}"
      echo "REPLACED: ${skill_name}"
      replaced_count=$((replaced_count + 1))
    else
      echo "CONFLICT: ${target_path} already exists and is not managed by this repository" >&2
      conflict_count=$((conflict_count + 1))
    fi
  else
    sync_skill "${target_path}" "${skill_dir}" "${skill_name}"
    echo "CREATED: ${skill_name}"
    created_count=$((created_count + 1))
  fi
done

echo
echo "Source skills: ${source_count}"
echo "Created: ${created_count}"
echo "Synced: ${synced_count}"
echo "Replaced: ${replaced_count}"
echo "Conflicts: ${conflict_count}"
echo "Target: ${TARGET_DIR}"

if [[ "${conflict_count}" -gt 0 ]]; then
  echo "Install finished with conflicts. Re-run with --replace-existing if these same-name skills should be managed by this repository." >&2
  exit 1
fi

if [[ "${source_count}" -eq 0 ]]; then
  echo "ERROR: no valid skills found under ${SOURCE_DIR}" >&2
  exit 1
fi

echo "Install finished. Reload Cursor if newly copied skills are not discovered immediately."
