#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
source "${SCRIPT_DIR}/load_local_config.sh"

usage() {
  cat <<'EOF'
Usage:
  feishu_webhook_post.sh --text "<message>"
  feishu_webhook_post.sh --file "<path>"
  feishu_webhook_post.sh --card-file "<path>"
  feishu_webhook_post.sh --crash-webhook --text "<message>"
  echo "message" | feishu_webhook_post.sh

Env:
  FEISHU_WEBHOOK_URL      MR 通知 Webhook（默认）
  FEISHU_CRASH_WEBHOOK    崩溃率通知 Webhook（配合 --crash-webhook）

Notes:
  --card-file 发送完整 interactive 卡片 JSON（支持 schema 2.0 table 等）。
  文件可为完整 webhook body（含 msg_type），或仅 card 对象。
EOF
}

json_escape() {
  # Escapes for a JSON string value.
  # - backslash, quote
  # - newline, carriage return, tab
  local s="${1-}"
  s="${s//\\/\\\\}"
  s="${s//\"/\\\"}"
  s="${s//$'\n'/\\n}"
  s="${s//$'\r'/\\r}"
  s="${s//$'\t'/\\t}"
  printf '%s' "$s"
}

use_crash_webhook=false
if [[ "${1-}" == "--crash-webhook" ]]; then
  use_crash_webhook=true
  shift
fi

if [[ "${use_crash_webhook}" == "true" ]]; then
  webhook_url="${FEISHU_CRASH_WEBHOOK:-}"
else
  webhook_url="${FEISHU_WEBHOOK_URL:-}"
  if [[ -z "$webhook_url" ]] && command -v security >/dev/null 2>&1; then
    webhook_url="$(security find-generic-password -a "$USER" -s "YCMathHarmony Feishu Webhook" -w 2>/dev/null || true)"
  fi
fi
if [[ -z "$webhook_url" ]]; then
  if [[ "${use_crash_webhook}" == "true" ]]; then
    echo "ERROR: configure FEISHU_CRASH_WEBHOOK" >&2
  else
    echo "ERROR: configure FEISHU_WEBHOOK_URL or macOS Keychain service 'YCMathHarmony Feishu Webhook'" >&2
  fi
  exit 2
fi

text=""
payload=""
if [[ $# -eq 0 ]]; then
  text="$(cat)"
else
  case "${1-}" in
    -h|--help)
      usage
      exit 0
      ;;
    --text)
      text="${2-}"
      shift 2 || true
      ;;
    --file)
      file="${2-}"
      if [[ -z "$file" || ! -f "$file" ]]; then
        echo "ERROR: file not found: $file" >&2
        exit 2
      fi
      text="$(cat "$file")"
      shift 2 || true
      ;;
    --card-file)
      card_file="${2-}"
      if [[ -z "$card_file" || ! -f "$card_file" ]]; then
        echo "ERROR: card file not found: $card_file" >&2
        exit 2
      fi
      payload="$(node -e '
const fs = require("fs");
const raw = fs.readFileSync(process.argv[1], "utf8");
let value;
try {
  value = JSON.parse(raw);
} catch (error) {
  console.error(`ERROR: invalid card JSON: ${error.message}`);
  process.exit(2);
}
if (value && typeof value === "object" && value.msg_type) {
  process.stdout.write(JSON.stringify(value));
  process.exit(0);
}
if (value && typeof value === "object" && (value.schema || value.header || value.body || value.elements || value.config)) {
  process.stdout.write(JSON.stringify({ msg_type: "interactive", card: value }));
  process.exit(0);
}
console.error("ERROR: --card-file must contain a webhook body or card object");
process.exit(2);
' "${card_file}")"
      shift 2 || true
      ;;
    *)
      usage >&2
      exit 2
      ;;
  esac
fi

consumed_skip_notes=false
if [[ "${use_crash_webhook}" != "true" && -z "${payload}" ]]; then
  skip_notes_file="${AGC_SKIP_NOTES_FILE:-/tmp/agc_crash_skip_notes.txt}"
  if [[ -s "${skip_notes_file}" ]]; then
    text+=$'\n\n'"$(<"${skip_notes_file}")"
    consumed_skip_notes=true
  fi
fi

if [[ -z "${payload}" ]]; then
  if [[ -z "${text}" ]]; then
    echo "ERROR: message is empty" >&2
    exit 2
  fi

  agc_detail_url=""
  card_text=""
  while IFS= read -r line || [[ -n "${line}" ]]; do
    if [[ "${line}" == AGC崩溃详情:* || "${line}" == AGC崩溃详情：* ]]; then
      candidate="${line#AGC崩溃详情}"
      candidate="${candidate#:}"
      candidate="${candidate#：}"
      candidate="${candidate#"${candidate%%[![:space:]]*}"}"
      if [[ "${candidate}" == https://* || "${candidate}" == http://* ]]; then
        agc_detail_url="${candidate}"
        continue
      fi
    fi
    if [[ -n "${card_text}" ]]; then
      card_text+=$'\n'
    fi
    card_text+="${line}"
  done <<< "${text}"

  escaped="$(json_escape "$text")"
  if [[ -n "${agc_detail_url}" ]]; then
    escaped="$(json_escape "${card_text}")"
    escaped_url="$(json_escape "${agc_detail_url}")"
    payload="{\"msg_type\":\"interactive\",\"card\":{\"config\":{\"wide_screen_mode\":true},\"elements\":[{\"tag\":\"div\",\"text\":{\"tag\":\"lark_md\",\"content\":\"${escaped}\"}},{\"tag\":\"action\",\"actions\":[{\"tag\":\"button\",\"text\":{\"tag\":\"plain_text\",\"content\":\"打开 AGC 崩溃详情\"},\"type\":\"primary\",\"url\":\"${escaped_url}\"}]}]}}"
  else
    payload="{\"msg_type\":\"text\",\"content\":{\"text\":\"${escaped}\"}}"
  fi
fi

response_file="$(mktemp)"
trap 'rm -f "$response_file"' EXIT

retry_count="${FEISHU_RETRY_COUNT:-3}"
if ! [[ "${retry_count}" =~ ^[1-9][0-9]*$ ]]; then
  echo "ERROR: FEISHU_RETRY_COUNT must be a positive integer" >&2
  exit 2
fi

http_code="000"
for ((attempt = 1; attempt <= retry_count; attempt++)); do
  : > "${response_file}"
  transport_ok=true
  if ! http_code="$(curl -sS -o "$response_file" -w '%{http_code}' --fail-with-body -X POST \
      -H "Content-Type: application/json" \
      -d "$payload" \
      "${webhook_url}")"; then
    transport_ok=false
  fi
  resp="$(cat "$response_file")"
  if [[ "${transport_ok}" == "true" && "$http_code" -ge 200 && "$http_code" -lt 300 ]] &&
    echo "$resp" | grep -qE '"StatusCode"[[:space:]]*:[[:space:]]*0|"code"[[:space:]]*:[[:space:]]*0'; then
    if [[ -n "${AGC_SKILL_NOTIFY_SENT_FILE:-}" ]]; then
      printf 'sent\n' > "${AGC_SKILL_NOTIFY_SENT_FILE}"
    fi
    if [[ "${consumed_skip_notes}" == "true" ]]; then
      rm -f "${skip_notes_file}"
    fi
    echo "$resp"
    exit 0
  fi
  if [[ "${attempt}" -lt "${retry_count}" ]]; then
    echo "WARN: Feishu webhook attempt ${attempt}/${retry_count} failed; retrying" >&2
    sleep "${attempt}"
  fi
done

echo "ERROR: Feishu webhook failed after ${retry_count} attempts (HTTP ${http_code})" >&2
cat "$response_file" >&2
exit 1

