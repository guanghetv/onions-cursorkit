#!/usr/bin/env bash
set -euo pipefail

DEFAULT_WEBHOOK="https://open.feishu.cn/open-apis/bot/v2/hook/40273d0b-e8eb-4b3b-86e3-62283dd544ff"

usage() {
  cat <<'EOF'
Usage:
  feishu_notify.sh --text "<message>"
  feishu_notify.sh --file "<path>"
  feishu_notify.sh --summary-file "<json>"
  feishu_notify.sh --blocked --stage "<stage>" --reason "<reason>"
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

webhook_url="${FEISHU_PERF_MEMORY_SCAN_WEBHOOK:-${DEFAULT_WEBHOOK}}"
mode=""
text=""
stage=""
reason=""
summary_file=""
file=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    -h|--help) usage; exit 0 ;;
    --text) mode="text"; text="${2-}"; shift 2 ;;
    --file) mode="file"; file="${2-}"; shift 2 ;;
    --summary-file) mode="summary"; summary_file="${2-}"; shift 2 ;;
    --blocked) mode="blocked"; shift ;;
    --stage) stage="${2-}"; shift 2 ;;
    --reason) reason="${2-}"; shift 2 ;;
    *) echo "Unknown arg: $1" >&2; usage >&2; exit 2 ;;
  esac
done

if [[ "${mode}" == "file" ]]; then
  if [[ -z "${file}" || ! -f "${file}" ]]; then
    echo "ERROR: file not found: ${file}" >&2
    exit 2
  fi
  text="$(cat "${file}")"
elif [[ "${mode}" == "summary" ]]; then
  if [[ -z "${summary_file}" || ! -f "${summary_file}" ]]; then
    echo "ERROR: summary file not found: ${summary_file}" >&2
    exit 2
  fi
  text="$(python3 - "${summary_file}" <<'PY'
import json, sys
data = json.load(open(sys.argv[1], encoding="utf-8"))
mrs = data.get("mrs") or []
manual = data.get("manual") or []
skipped = data.get("skipped") or []
lines = ["鸿蒙性能/内存扫描结果"]
if mrs:
    lines.append("")
    lines.append("已创建 MR：")
    for item in mrs:
        lines.append(f"- {item.get('key')}: 修复 {item.get('fixedCount', 0)} 项 {item.get('mrUrl', '')}")
if manual:
    lines.append("")
    lines.append("待人工：")
    for item in manual:
        note = item.get("note") or ""
        lines.append(f"- {item.get('key')}: {item.get('count', 0)} 项 {note}")
if skipped:
    lines.append("")
    lines.append("跳过：")
    for item in skipped:
        extra = item.get("mrUrl") or ""
        lines.append(f"- {item.get('key')}: {item.get('reason', '')} {extra}".rstrip())
if not mrs and not manual:
    lines.append("")
    lines.append("本次未发现可交付问题。")
print("\n".join(lines))
PY
)"
elif [[ "${mode}" == "blocked" ]]; then
  if [[ -z "${reason}" ]]; then
    echo "ERROR: --blocked requires --reason" >&2
    exit 2
  fi
  text="鸿蒙性能/内存扫描中断
阶段: ${stage:-unknown}
原因: ${reason}"
elif [[ "${mode}" != "text" ]]; then
  usage >&2
  exit 2
fi

if [[ -z "${text}" ]]; then
  echo "ERROR: message is empty" >&2
  exit 2
fi

escaped="$(json_escape "${text}")"
payload="{\"msg_type\":\"text\",\"content\":{\"text\":\"${escaped}\"}}"

response_file="$(mktemp)"
trap 'rm -f "$response_file"' EXIT
retry_count="${FEISHU_RETRY_COUNT:-3}"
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
    echo "$resp"
    echo "FEISHU_PERF_MEMORY_SCAN_NOTIFICATION=sent"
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
