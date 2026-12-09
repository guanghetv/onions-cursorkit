#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
SKILL_DIR="$(cd "${SCRIPT_DIR}/.." && pwd -P)"
MAP_FILE="${SKILL_DIR}/references/repo-map.json"
CACHE_ROOT="${HOME}/.cache/ycmath-harmony/perf-memory-scan"
HOST="gitlab.yc345.tv"

usage() {
  cat <<'EOF'
Usage:
  prepare_scan_worktrees.sh --workspace <app-repo> [--out <json>] [--only <comma-keys>]
EOF
}

workspace=""
out_file="/tmp/perf-memory-scan-context.json"
only=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    -h|--help) usage; exit 0 ;;
    --workspace) workspace="${2-}"; shift 2 ;;
    --out) out_file="${2-}"; shift 2 ;;
    --only) only="${2-}"; shift 2 ;;
    *) echo "Unknown arg: $1" >&2; usage >&2; exit 2 ;;
  esac
done

if [[ -z "${workspace}" || ! -d "${workspace}/.git" && ! -f "${workspace}/.git" ]]; then
  echo "ERROR: --workspace must be a git repository" >&2
  exit 2
fi
workspace="$(cd "${workspace}" && pwd -P)"

if [[ ! -f "${MAP_FILE}" ]]; then
  echo "ERROR: missing ${MAP_FILE}" >&2
  exit 2
fi

DATE_TAG="$(date +%Y%m%d)"
mkdir -p "${CACHE_ROOT}/repos" "${CACHE_ROOT}/worktrees" "$(dirname "${out_file}")"

json_escape() {
  local s="${1-}"
  s="${s//\\/\\\\}"
  s="${s//\"/\\\"}"
  s="${s//$'\n'/\\n}"
  printf '%s' "$s"
}

should_include() {
  local key="$1"
  [[ -z "${only}" ]] && return 0
  [[ ",${only}," == *",${key},"* ]]
}

resolve_sdk_branch() {
  local repo="$1"
  if git -C "${repo}" rev-parse --verify --quiet "origin/main" >/dev/null; then
    echo "main"
    return 0
  fi
  if git -C "${repo}" rev-parse --verify --quiet "origin/master" >/dev/null; then
    echo "master"
    return 0
  fi
  return 1
}

ensure_worktree() {
  local repo="$1"
  local branch="$2"
  local wt="$3"
  if [[ -d "${wt}" ]]; then
    if git -C "${wt}" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
      git -C "${wt}" fetch origin "${branch}" --quiet || git -C "${repo}" fetch origin "${branch}" --quiet || true
      git -C "${wt}" checkout --detach "origin/${branch}" >/dev/null 2>&1 || true
      echo "${wt}"
      return 0
    fi
    echo "ERROR: worktree path exists but is not a git worktree: ${wt}" >&2
    return 1
  fi
  git -C "${repo}" worktree add --detach "${wt}" "origin/${branch}" >/dev/null
  echo "${wt}"
}

entries_json=""
append_entry() {
  local key="$1" kind="$2" project_path="$3" target="$4" repo="$5" worktree="$6" sha="$7" status="$8" reason="$9"
  local chunk
  chunk="$(cat <<EOF
{"key":"$(json_escape "$key")","kind":"$(json_escape "$kind")","projectPath":"$(json_escape "$project_path")","targetBranch":"$(json_escape "$target")","repo":"$(json_escape "$repo")","worktree":"$(json_escape "$worktree")","baselineSha":"$(json_escape "$sha")","status":"$(json_escape "$status")","reason":"$(json_escape "$reason")"}
EOF
)"
  if [[ -z "${entries_json}" ]]; then
    entries_json="${chunk}"
  else
    entries_json="${entries_json},${chunk}"
  fi
}

# --- app ---
if should_include "app"; then
  git -C "${workspace}" fetch origin develop
  if ! git -C "${workspace}" rev-parse --verify --quiet origin/develop >/dev/null; then
    echo "ERROR: origin/develop not found in ${workspace}" >&2
    exit 1
  fi
  app_origin="$(git -C "${workspace}" remote get-url origin)"
  app_path="${app_origin}"
  app_path="${app_path#git@${HOST}:}"
  app_path="${app_path#https://${HOST}/}"
  app_path="${app_path%.git}"
  app_wt="${CACHE_ROOT}/worktrees/app-${DATE_TAG}"
  if ensure_worktree "${workspace}" "develop" "${app_wt}"; then
    sha="$(git -C "${app_wt}" rev-parse HEAD)"
    append_entry "app" "app" "${app_path}" "develop" "${workspace}" "${app_wt}" "${sha}" "ready" ""
    echo "READY app worktree=${app_wt} sha=${sha}"
  else
    append_entry "app" "app" "${app_path}" "develop" "${workspace}" "" "" "skipped" "failed to create worktree"
  fi
fi

map_keys=()
map_paths=()
while IFS=$'\t' read -r key path; do
  [[ -z "${key}" ]] && continue
  map_keys+=("${key}")
  map_paths+=("${path}")
done < <(python3 - "${MAP_FILE}" <<'PY'
import json, sys
data = json.load(open(sys.argv[1], encoding="utf-8"))
for sdk in data.get("sdks", []):
    print(f"{sdk['key']}\t{sdk['projectPath']}")
PY
)

for i in "${!map_keys[@]}"; do
  key="${map_keys[$i]}"
  project_path="${map_paths[$i]}"
  should_include "${key}" || continue
  repo="${CACHE_ROOT}/repos/${key}"
  git_url="git@${HOST}:${project_path}.git"
  if [[ ! -d "${repo}/.git" ]]; then
    if ! git clone --origin origin "${git_url}" "${repo}"; then
      append_entry "${key}" "sdk" "${project_path}" "" "${repo}" "" "" "skipped" "clone failed: ${git_url}"
      echo "SKIP ${key} clone failed" >&2
      continue
    fi
  else
    if ! git -C "${repo}" fetch origin; then
      append_entry "${key}" "sdk" "${project_path}" "" "${repo}" "" "" "skipped" "fetch failed"
      echo "SKIP ${key} fetch failed" >&2
      continue
    fi
  fi
  if [[ -n "$(git -C "${repo}" status --porcelain 2>/dev/null || true)" ]]; then
    append_entry "${key}" "sdk" "${project_path}" "" "${repo}" "" "" "skipped" "cache repo is dirty; refused to reset"
    echo "SKIP ${key} dirty cache repo ${repo}" >&2
    continue
  fi
  if ! target="$(resolve_sdk_branch "${repo}")"; then
    append_entry "${key}" "sdk" "${project_path}" "" "${repo}" "" "" "skipped" "neither origin/main nor origin/master"
    echo "SKIP ${key} no main/master" >&2
    continue
  fi
  wt="${CACHE_ROOT}/worktrees/${key}-${DATE_TAG}"
  if ! ensure_worktree "${repo}" "${target}" "${wt}"; then
    append_entry "${key}" "sdk" "${project_path}" "${target}" "${repo}" "" "" "skipped" "failed to create worktree"
    continue
  fi
  sha="$(git -C "${wt}" rev-parse HEAD)"
  append_entry "${key}" "sdk" "${project_path}" "${target}" "${repo}" "${wt}" "${sha}" "ready" ""
  echo "READY ${key} branch=${target} worktree=${wt} sha=${sha}"
done

cat > "${out_file}" <<EOF
{"generatedAt":"$(date -u +%Y-%m-%dT%H:%M:%SZ)","cacheRoot":"$(json_escape "${CACHE_ROOT}")","repos":[${entries_json}]}
EOF

echo "CONTEXT_FILE=${out_file}"
python3 - "${out_file}" <<'PY'
import json, sys
data = json.load(open(sys.argv[1], encoding="utf-8"))
ready = sum(1 for r in data["repos"] if r.get("status") == "ready")
skipped = sum(1 for r in data["repos"] if r.get("status") != "ready")
print(f"READY_COUNT={ready}")
print(f"SKIPPED_COUNT={skipped}")
PY
