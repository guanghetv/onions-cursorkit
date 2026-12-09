#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
# shellcheck disable=SC1091
source "${SCRIPT_DIR}/load_gitlab_token.sh"

usage() {
  cat <<'EOF'
Usage:
  gitlab_create_mr.sh --repo <git-dir> --target <branch> --title "<title>" --description-file "<path>" [--source <branch>]
EOF
}

json_escape() {
  local s="${1-}"
  s="${s//\\/\\\\}"
  s="${s//\"/\\\"}"
  s="${s//$'\n'/\\n}"
  s="${s//$'\r'/\\r}"
  s="${s//$'\t'/\\t}"
  printf '%s' "$s"
}

urlencode_project_path() {
  local p="${1-}"
  p="${p//\//%2F}"
  printf '%s' "$p"
}

repo=""
target=""
title=""
desc_file=""
source=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    -h|--help) usage; exit 0 ;;
    --repo) repo="${2-}"; shift 2 ;;
    --target) target="${2-}"; shift 2 ;;
    --title) title="${2-}"; shift 2 ;;
    --description-file) desc_file="${2-}"; shift 2 ;;
    --source) source="${2-}"; shift 2 ;;
    *) echo "Unknown arg: $1" >&2; usage >&2; exit 2 ;;
  esac
done

if [[ -z "$target" || -z "$title" || -z "$desc_file" ]]; then
  usage >&2
  exit 2
fi
if [[ ! -f "$desc_file" ]]; then
  echo "ERROR: description file not found: $desc_file" >&2
  exit 2
fi
if [[ -n "${repo}" ]]; then
  cd "${repo}"
fi
if [[ -z "$source" ]]; then
  source="$(git branch --show-current)"
fi
if [[ -z "$source" ]]; then
  echo "ERROR: cannot determine current branch (source)" >&2
  exit 2
fi

desc="$(cat "$desc_file")"
token="${GITLAB_TOKEN:-}"
if [[ -z "$token" ]] && command -v security >/dev/null 2>&1; then
  token="$(security find-generic-password -a "$USER" -s "YCMathHarmony GitLab Token" -w 2>/dev/null || true)"
fi

if command -v glab >/dev/null 2>&1; then
  if ! out="$(glab mr create \
      --source-branch "$source" \
      --target-branch "$target" \
      --title "$title" \
      --description "$desc" \
      --yes 2>&1)"; then
    echo "$out" >&2
    echo "ERROR: glab failed to create merge request" >&2
    echo "MR_ERROR_STAGE=create_mr" >&2
    exit 1
  fi
  echo "$out"
  mr_url="$(printf '%s\n' "$out" | grep -Eo 'https?://[^[:space:]]+/-/merge_requests/[0-9]+' | head -n 1 || true)"
  if [[ -n "$mr_url" ]]; then
    echo "MR_URL=${mr_url}"
    exit 0
  fi
  echo "ERROR: merge request may exist, but glab returned no MR URL" >&2
  echo "MR_ERROR_STAGE=parse_mr_url" >&2
  exit 1
fi

if [[ -z "$token" ]]; then
  echo "ERROR: glab not found; configure GITLAB_TOKEN or macOS Keychain service 'YCMathHarmony GitLab Token'" >&2
  echo "MR_ERROR_STAGE=credentials" >&2
  exit 2
fi

origin_url="$(git remote get-url origin 2>/dev/null || true)"
if [[ -z "$origin_url" ]]; then
  echo "ERROR: cannot read git remote origin url" >&2
  exit 2
fi

host="${GITLAB_HOST:-}"
project_path=""
if [[ "$origin_url" =~ ^git@([^:]+):(.+)$ ]]; then
  [[ -z "$host" ]] && host="${BASH_REMATCH[1]}"
  project_path="${BASH_REMATCH[2]}"
elif [[ "$origin_url" =~ ^https?://([^/]+)/(.+)$ ]]; then
  [[ -z "$host" ]] && host="${BASH_REMATCH[1]}"
  project_path="${BASH_REMATCH[2]}"
else
  echo "ERROR: unsupported origin url: $origin_url" >&2
  exit 2
fi

project_path="${project_path%.git}"
scheme="${GITLAB_SCHEME:-https}"
api="${scheme}://${host}/api/v4"
enc_path="$(urlencode_project_path "$project_path")"

response_file="$(mktemp)"
trap 'rm -f "$response_file"' EXIT

if ! http_code="$(curl -sS -o "$response_file" -w '%{http_code}' --fail-with-body -X POST \
    -H "PRIVATE-TOKEN: ${token}" \
    --data-urlencode "source_branch=${source}" \
    --data-urlencode "target_branch=${target}" \
    --data-urlencode "title=${title}" \
    --data-urlencode "description=${desc}" \
    "${api}/projects/${enc_path}/merge_requests")"; then
  echo "ERROR: GitLab API request failed" >&2
  cat "$response_file" >&2
  echo "MR_ERROR_STAGE=create_mr" >&2
  exit 1
fi

resp="$(cat "$response_file")"
echo "$resp"
mr_url="$(echo "$resp" | tr -d '\n' | sed -n 's/.*"web_url"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p' || true)"
if [[ "$http_code" -lt 200 || "$http_code" -ge 300 || -z "$mr_url" ]]; then
  echo "ERROR: GitLab API did not return a valid MR URL (HTTP ${http_code})" >&2
  echo "MR_ERROR_STAGE=parse_mr_url" >&2
  exit 1
fi
echo "MR_URL=${mr_url}"
