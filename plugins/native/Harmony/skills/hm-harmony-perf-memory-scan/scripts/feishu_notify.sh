#!/usr/bin/env bash
# 飞书通知：Webhook 必须本机注入，禁止在仓库写死默认地址。
set -euo pipefail

# 与其它鸿蒙 skill 一致：仓库外 env；也可用 FEISHU_PERF_MEMORY_SCAN_WEBHOOK / 自定义路径。
load_injected_config() {
  local config_file="${PERF_MEMORY_SCAN_CONFIG:-${HOME}/.config/ycmath-harmony/perf-memory-scan.env}"
  [[ -f "${config_file}" ]] || return 0
  local mode
  if [[ "$(uname -s)" == "Darwin" ]]; then
    mode="$(stat -f '%Lp' "${config_file}")"
  else
    mode="$(stat -c '%a' "${config_file}")"
  fi
  if (( (8#${mode} & 8#077) != 0 )); then
    echo "ERROR: credential file must not be accessible by group/others: ${config_file} (mode ${mode})" >&2
    return 1
  fi
  while IFS= read -r line || [[ -n "${line}" ]]; do
    line="${line#"${line%%[![:space:]]*}"}"
    line="${line%"${line##*[![:space:]]}"}"
    [[ -z "${line}" || "${line}" == \#* || "${line}" != *=* ]] && continue
    local key="${line%%=*}"
    local value="${line#*=}"
    key="${key%"${key##*[![:space:]]}"}"
    value="${value#"${value%%[![:space:]]*}"}"
    value="${value%"${value##*[![:space:]]}"}"
    [[ "${key}" == "FEISHU_PERF_MEMORY_SCAN_WEBHOOK" ]] || continue
    if [[ ${#value} -ge 2 ]]; then
      local first="${value:0:1}"
      local last="${value: -1}"
      if [[ "${first}" == "'" && "${last}" == "'" ]] || [[ "${first}" == '"' && "${last}" == '"' ]]; then
        value="${value:1:${#value}-2}"
      fi
    fi
    export "${key}=${value}"
  done < "${config_file}"
}

usage() {
  cat <<'EOF'
Usage:
  feishu_notify.sh --text "<message>"
  feishu_notify.sh --file "<path>"
  feishu_notify.sh --summary-file "<json>"
  feishu_notify.sh --blocked --stage "<stage>" --reason "<reason>"

Webhook: FEISHU_PERF_MEMORY_SCAN_WEBHOOK，或 ~/.config/ycmath-harmony/perf-memory-scan.env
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

load_injected_config
webhook_url="${FEISHU_PERF_MEMORY_SCAN_WEBHOOK:-}"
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

if [[ -z "${webhook_url}" ]]; then
  echo "ERROR: configure FEISHU_PERF_MEMORY_SCAN_WEBHOOK or ~/.config/ycmath-harmony/perf-memory-scan.env" >&2
  exit 2
fi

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
