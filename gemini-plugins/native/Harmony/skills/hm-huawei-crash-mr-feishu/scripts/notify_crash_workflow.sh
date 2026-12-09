#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
CONTEXT_FILE="${AGC_CONTEXT_FILE:-/tmp/agc_crash_fix_context.json}"
TYPE=""
REASON=""
SOLUTION=""
DETAILS_FILE=""
SKIPPED_DIR="${HOME}/Library/Application Support/YCMathHarmony/agc-skipped"

usage() {
  cat <<'EOF'
Usage:
  notify_crash_workflow.sh --type <chain-har|external-har|system-issue|already-fixed|mr-blocked|mapping-missing|verify-failed|partial-failure> \
    [--context <file>] [--reason <text>] [--solution <text>] [--details-file <json>]
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --type|--context|--reason|--solution|--details-file)
      if [[ $# -lt 2 ]]; then
        echo "ERROR: missing value for $1" >&2
        exit 2
      fi
      ;;
  esac
  case "$1" in
    --type)
      TYPE="${2:-}"
      shift 2
      ;;
    --context)
      CONTEXT_FILE="${2:-}"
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
    --details-file)
      DETAILS_FILE="${2:-}"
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

if [[ -z "${TYPE}" || ! -f "${CONTEXT_FILE}" ]]; then
  usage >&2
  exit 2
fi
if [[ -n "${DETAILS_FILE}" && ! -f "${DETAILS_FILE}" ]]; then
  echo "ERROR: details file not found: ${DETAILS_FILE}" >&2
  exit 2
fi

message="$(node -e '
const fs = require("fs");
const type = process.argv[1];
const context = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const reason = process.argv[3] || "未提供";
const solution = process.argv[4] || "请人工检查并接管后续处理。";
const details = process.argv[5] ? JSON.parse(fs.readFileSync(process.argv[5], "utf8")) : {};
const titles = {
  "chain-har": "【鸿蒙线上崩溃处理暂停：链式 HAR】",
  "external-har": "【鸿蒙线上崩溃已跳过：第三方 HAR 无法规避】",
  "system-issue": "【鸿蒙线上崩溃已跳过：HarmonyOS 系统问题】",
  "already-fixed": "【鸿蒙线上崩溃检查完成：develop 已包含修复】",
  "mr-blocked": "【鸿蒙线上崩溃处理暂停：存在同模块 MR】",
  "mapping-missing": "【鸿蒙线上崩溃处理暂停：HAR 映射缺失】",
  "verify-failed": "【鸿蒙线上崩溃处理暂停：联合构建失败】",
  "partial-failure": "【鸿蒙线上崩溃 MR 创建失败】"
};
if (!titles[type]) {
  console.error(`ERROR: unsupported notification type: ${type}`);
  process.exit(2);
}
const lines = [
  titles[type],
  `影响版本：${context.version || "未知"}`,
  `崩溃摘要：${context.issueTitle || "未知"}`,
  `原因：${reason}`,
];
const conflicts = details.conflicts || [];
for (const conflict of conflicts) {
  lines.push(`冲突 MR：${conflict.title || ""} ${conflict.webUrl || ""}`.trim());
  if (conflict.matchedPaths?.length) lines.push(`冲突路径：${conflict.matchedPaths.join(", ")}`);
}
const results = details.mrResults || [];
for (const result of results) {
  lines.push(`${result.repoKey || result.type || "仓库"} MR：${result.mrUrl || result.error || result.status || "未知"}`);
}
if (details.repositories?.length) lines.push(`涉及 HAR：${details.repositories.join(" -> ")}`);
if (details.failedStage) lines.push(`失败阶段：${details.failedStage}`);
lines.push(`建议方案：${solution}`);
if (context.agcDetailUrl) lines.push(`AGC崩溃详情：${context.agcDetailUrl}`);
process.stdout.write(lines.join("\n"));
' "${TYPE}" "${CONTEXT_FILE}" "${REASON}" "${SOLUTION}" "${DETAILS_FILE}")"

record_skip=false
if [[ "${TYPE}" == "external-har" || "${TYPE}" == "system-issue" ]]; then
  record_skip=true
fi

if [[ "${record_skip}" == "true" ]]; then
  skip_notes_file="${AGC_SKIP_NOTES_FILE:-/tmp/agc_crash_skip_notes.txt}"
  printf '%s\n' "${message}" >> "${skip_notes_file}"
  echo "SKIP_NOTE_FILE=${skip_notes_file}"
else
  "${SCRIPT_DIR}/feishu_webhook_post.sh" --text "${message}"
  echo "FEISHU_WORKFLOW_NOTIFICATION=sent"
fi

if [[ "${record_skip}" == "true" ]]; then
  skip_marker="$(SKIP_STATE_MODULE="${SCRIPT_DIR}/select_unprocessed_issue.mjs" node --input-type=module -e '
import fs from "node:fs";
import { pathToFileURL } from "node:url";
const module = await import(pathToFileURL(process.env.SKIP_STATE_MODULE));
const context = JSON.parse(fs.readFileSync(process.argv[1], "utf8"));
const marker = module.writeSkippedMarker(process.argv[2], {
  id: context.issueId,
  title: context.issueTitle,
  version: context.version,
}, process.argv[3], process.argv[4]);
process.stdout.write(marker);
' "${CONTEXT_FILE}" "${SKIPPED_DIR}" "${TYPE}" "${REASON}")"
  echo "SKIP_MARKER=${skip_marker}"
  echo "SKIP_RECORDED=true"
  node "${SCRIPT_DIR}/cleanup_crash_worktrees.mjs" --context "${CONTEXT_FILE}"
elif [[ "${TYPE}" == "already-fixed" ]]; then
  node "${SCRIPT_DIR}/cleanup_crash_worktrees.mjs" --context "${CONTEXT_FILE}"
fi
