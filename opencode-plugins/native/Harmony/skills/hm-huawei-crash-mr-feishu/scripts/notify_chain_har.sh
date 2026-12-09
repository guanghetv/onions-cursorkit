#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
CONTEXT_FILE="${AGC_CONTEXT_FILE:-/tmp/agc_crash_fix_context.json}"
REASON=""
SOLUTION=""
REPOSITORIES=()

usage() {
  cat <<'EOF'
Usage:
  notify_chain_har.sh --repo-key <key> --repo-key <key> \
    --reason "<analysis>" --solution "<solution>" [--context <file>]
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --repo-key|--reason|--solution|--context)
      if [[ $# -lt 2 ]]; then
        echo "ERROR: missing value for $1" >&2
        exit 2
      fi
      ;;
  esac
  case "$1" in
    --repo-key)
      REPOSITORIES+=("${2:-}")
      shift 2
      ;;
    --reason)
      REASON="${2:-}"
      shift 2
      ;;
    --solution)
      SOLUTION="${2:-}"
      shift 2
      ;;
    --context)
      CONTEXT_FILE="${2:-}"
      shift 2
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "ERROR: unknown argument: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

if [[ "${#REPOSITORIES[@]}" -lt 2 || -z "${REASON}" || -z "${SOLUTION}" ]]; then
  usage >&2
  exit 2
fi

details_file="$(mktemp)"
trap 'rm -f "${details_file}"' EXIT
node -e '
const fs = require("fs");
fs.writeFileSync(process.argv[1], JSON.stringify({ repositories: process.argv.slice(2) }, null, 2));
' "${details_file}" "${REPOSITORIES[@]}"

"${SCRIPT_DIR}/notify_crash_workflow.sh" \
  --type chain-har \
  --context "${CONTEXT_FILE}" \
  --reason "${REASON}" \
  --solution "${SOLUTION}" \
  --details-file "${details_file}"

echo "MODE=chain_notify_only"
echo "PROCESSED_MARKER_WRITTEN=false"
