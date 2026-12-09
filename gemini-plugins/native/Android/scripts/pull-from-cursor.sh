#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
SOURCE_DIR="${REPO_ROOT}/skills"
TARGET_DIR="${CURSOR_SKILLS_DIR:-${HOME}/.cursor/skills}"
MARKER_FILE=".yc-android-skill-source"
DRY_RUN=false

usage() {
  cat <<'EOF'
Usage: ./Android/scripts/pull-from-cursor.sh [--dry-run]

Run from the nativeskills repository root (script path stays under Android/scripts/).

Options:
  --dry-run    Show managed skills that would be pulled back, without writing files.
  -h, --help   Show this help.
EOF
}

while [[ "$#" -gt 0 ]]; do
  case "$1" in
    --dry-run)
      DRY_RUN=true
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

resolve_path() {
  python3 -c 'import os, sys; print(os.path.realpath(sys.argv[1]))' "$1"
}

marker_value() {
  local marker_path="$1"
  local key="$2"

  python3 - "$marker_path" "$key" <<'PY'
import sys

marker_path, wanted_key = sys.argv[1:3]
with open(marker_path, "r", encoding="utf-8") as marker:
    for line in marker:
        key, separator, value = line.rstrip("\n").partition("=")
        if separator and key == wanted_key:
            print(value)
            sys.exit(0)
sys.exit(1)
PY
}

is_managed_target() {
  local skill_dir="$1"
  local cursor_skill_dir="$2"
  local marker_path="${cursor_skill_dir}/${MARKER_FILE}"

  [[ -d "${cursor_skill_dir}" && -f "${marker_path}" ]] || return 1

  local marker_repo
  local marker_source
  marker_repo="$(marker_value "${marker_path}" "repo" 2>/dev/null || true)"
  marker_source="$(marker_value "${marker_path}" "source" 2>/dev/null || true)"

  [[ -n "${marker_repo}" && -n "${marker_source}" ]] || return 1
  [[ "$(resolve_path "${marker_repo}")" == "$(resolve_path "${REPO_ROOT}")" ]] || return 1
  [[ "$(resolve_path "${marker_source}")" == "$(resolve_path "${skill_dir}")" ]] || return 1
}

pull_skill() {
  local cursor_skill_dir="$1"
  local skill_dir="$2"

  if [[ "${DRY_RUN}" == "true" ]]; then
    rsync -ani --delete --exclude "${MARKER_FILE}" "${cursor_skill_dir}/" "${skill_dir}/"
  else
    # Marker belongs to the Cursor copy only; the Git source tree should stay marker-free.
    rsync -a --delete --exclude "${MARKER_FILE}" "${cursor_skill_dir}/" "${skill_dir}/"
  fi
}

if [[ ! -d "${SOURCE_DIR}" ]]; then
  echo "ERROR: skills directory not found: ${SOURCE_DIR}" >&2
  exit 1
fi

if [[ ! -d "${TARGET_DIR}" ]]; then
  echo "ERROR: Cursor skills directory not found: ${TARGET_DIR}" >&2
  exit 1
fi

source_count=0
pulled_count=0
missing_count=0
skipped_count=0

echo "Pulling Cursor skill copies back to repository"
echo "Source: ${TARGET_DIR}"
echo "Target: ${SOURCE_DIR}"
if [[ "${DRY_RUN}" == "true" ]]; then
  echo "Mode: dry-run"
fi
echo

for skill_dir in "${SOURCE_DIR}"/*; do
  [[ -d "${skill_dir}" ]] || continue
  [[ -f "${skill_dir}/SKILL.md" ]] || continue

  source_count=$((source_count + 1))
  skill_name="$(basename "${skill_dir}")"
  cursor_skill_dir="${TARGET_DIR}/${skill_name}"

  if [[ ! -e "${cursor_skill_dir}" ]]; then
    echo "MISSING: ${skill_name} is not installed in Cursor skills directory"
    missing_count=$((missing_count + 1))
    continue
  fi

  if ! is_managed_target "${skill_dir}" "${cursor_skill_dir}"; then
    echo "SKIPPED: ${skill_name} is not marked as managed by this repository"
    skipped_count=$((skipped_count + 1))
    continue
  fi

  pull_skill "${cursor_skill_dir}" "${skill_dir}"
  if [[ "${DRY_RUN}" == "true" ]]; then
    echo "DRY-RUN: ${skill_name}"
  else
    echo "PULLED: ${skill_name}"
  fi
  pulled_count=$((pulled_count + 1))
done

echo
echo "Repository skills: ${source_count}"
echo "Pulled: ${pulled_count}"
echo "Missing: ${missing_count}"
echo "Skipped unmanaged: ${skipped_count}"
echo "Target repository: ${REPO_ROOT}"

if [[ "${source_count}" -eq 0 ]]; then
  echo "ERROR: no valid skills found under ${SOURCE_DIR}" >&2
  exit 1
fi

if [[ "${pulled_count}" -eq 0 ]]; then
  echo "No managed Cursor skill copies were pulled back." >&2
  exit 1
fi

echo "Pull finished. Run git diff to review changes before committing."
