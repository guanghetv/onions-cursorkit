#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
# shellcheck disable=SC1091
source "${SCRIPT_DIR}/load_gitlab_token.sh"

usage() {
  cat <<'EOF'
Usage:
  gitlab_list_open_perf_mr.sh --repo <git-dir>
EOF
}

repo=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    -h|--help) usage; exit 0 ;;
    --repo) repo="${2-}"; shift 2 ;;
    *) echo "Unknown arg: $1" >&2; usage >&2; exit 2 ;;
  esac
done

if [[ -z "${repo}" ]]; then
  usage >&2
  exit 2
fi
cd "${repo}"

token="${GITLAB_TOKEN:-}"
if [[ -z "$token" ]] && command -v security >/dev/null 2>&1; then
  token="$(security find-generic-password -a "$USER" -s "YCMathHarmony GitLab Token" -w 2>/dev/null || true)"
fi

if command -v glab >/dev/null 2>&1; then
  out="$(glab mr list --state opened --per-page 100 2>/dev/null || true)"
  match="$(printf '%s\n' "$out" | grep -E 'perf-scan/' | head -n 1 || true)"
  if [[ -n "${match}" ]]; then
    echo "SKIP_OPEN_MR=true"
    echo "OPEN_MR_LINE=${match}"
    url="$(printf '%s\n' "$match" | grep -Eo 'https?://[^[:space:]]+/-/merge_requests/[0-9]+' | head -n 1 || true)"
    [[ -n "${url}" ]] && echo "MR_URL=${url}"
    exit 0
  fi
  echo "SKIP_OPEN_MR=false"
  exit 0
fi

if [[ -z "$token" ]]; then
  echo "ERROR: glab not found; configure GITLAB_TOKEN" >&2
  exit 2
fi

origin_url="$(git remote get-url origin)"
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
enc_path="${project_path//\//%2F}"
scheme="${GITLAB_SCHEME:-https}"
resp_file="$(mktemp)"
trap 'rm -f "${resp_file}"' EXIT
curl -sS -H "PRIVATE-TOKEN: ${token}" \
  "${scheme}://${host}/api/v4/projects/${enc_path}/merge_requests?state=opened&per_page=100" \
  > "${resp_file}"
python3 - "${resp_file}" <<'PY'
import json, sys
path = sys.argv[1]
try:
    data = json.load(open(path, encoding="utf-8"))
except json.JSONDecodeError:
    print("ERROR: invalid GitLab MR list JSON", file=sys.stderr)
    sys.exit(1)
if not isinstance(data, list):
    print("ERROR: unexpected GitLab MR list payload", file=sys.stderr)
    sys.exit(1)
for mr in data:
    title = str(mr.get("title") or "")
    source = str(mr.get("source_branch") or "")
    url = str(mr.get("web_url") or "")
    if title.startswith("fix(perf-scan)") or source.startswith("perf-scan/"):
        print("SKIP_OPEN_MR=true")
        print(f"MR_URL={url}")
        print(f"OPEN_MR_LINE={source} {title}")
        sys.exit(0)
print("SKIP_OPEN_MR=false")
PY
