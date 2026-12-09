#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
CONTEXT_FILE="${AGC_CONTEXT_FILE:-}"
REASON=""
STAGE=""
SOLUTION="请根据原因处理后重新执行本 Skill。"
EXIT_CODE=""

usage() {
  cat <<'EOF'
Usage:
  notify_skill_blocked.sh --reason "<为什么无法继续>" \
    [--stage "<当前步骤>"] [--context <file>] [--solution "<建议>"] [--exit-code <n>]

Sends FEISHU_WEBHOOK_URL when this skill cannot continue. Context is optional.
Do not call this after a dedicated notify_crash_workflow / notify_all_processed
message for the same stop.
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --reason|--stage|--context|--solution|--exit-code)
      if [[ $# -lt 2 ]]; then
        echo "ERROR: missing value for $1" >&2
        exit 2
      fi
      ;;
  esac
  case "$1" in
    --reason)
      REASON="${2:-}"
      shift 2
      ;;
    --stage)
      STAGE="${2:-}"
      shift 2
      ;;
    --context)
      CONTEXT_FILE="${2:-}"
      shift 2
      ;;
    --solution)
      SOLUTION="${2:-}"
      shift 2
      ;;
    --exit-code)
      EXIT_CODE="${2:-}"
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

if [[ -z "${REASON}" ]]; then
  usage >&2
  exit 2
fi

context_arg=""
if [[ -n "${CONTEXT_FILE}" && -f "${CONTEXT_FILE}" ]]; then
  context_arg="${CONTEXT_FILE}"
fi

message="$(REASON="${REASON}" STAGE="${STAGE}" SOLUTION="${SOLUTION}" EXIT_CODE="${EXIT_CODE}" CONTEXT_FILE="${context_arg}" node -e '
const fs = require("fs");
const reason = process.env.REASON || "未提供";
const stage = process.env.STAGE || "";
const solution = process.env.SOLUTION || "请根据原因处理后重新执行本 Skill。";
const exitCode = process.env.EXIT_CODE || "";
const contextFile = process.env.CONTEXT_FILE || "";
let context = {};
if (contextFile) {
  try {
    context = JSON.parse(fs.readFileSync(contextFile, "utf8"));
  } catch {
    context = {};
  }
}
const lines = ["【鸿蒙线上崩溃处理中断】"];
if (stage) lines.push(`阶段：${stage}`);
if (exitCode) lines.push(`退出码：${exitCode}`);
lines.push(`影响版本：${context.version || "未知"}`);
lines.push(`崩溃摘要：${context.issueTitle || "未知"}`);
lines.push(`原因：${reason}`);
lines.push(`建议方案：${solution}`);
if (context.agcDetailUrl) lines.push(`AGC崩溃详情：${context.agcDetailUrl}`);
process.stdout.write(lines.join("\n"));
')"

"${SCRIPT_DIR}/feishu_webhook_post.sh" --text "${message}"
echo "FEISHU_BLOCKED_NOTIFICATION=sent"
echo "BLOCK_REASON=${REASON}"
