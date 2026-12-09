#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
AGC_SKILL_BLOCKED_STAGE="query_latest_crash_rate.sh"
source "${SCRIPT_DIR}/trap_skill_blocked.sh"
source "${SCRIPT_DIR}/load_local_config.sh"
OUT_FILE="${AGC_CRASH_RATE_FILE:-/tmp/agc_latest_crash_rate.json}"
DAYS="${AGC_DAYS:-7}"

online_version_json="$(node "${SCRIPT_DIR}/agc_get_online_version.mjs")"
online_version="$(node -e '
const value = JSON.parse(process.argv[1]).versionName;
if (!value) process.exit(1);
process.stdout.write(String(value));
' "${online_version_json}")"
online_version_code="$(node -e '
const value = JSON.parse(process.argv[1]).versionCode;
if (value === undefined || value === null) process.exit(1);
process.stdout.write(String(value));
' "${online_version_json}")"

node "${SCRIPT_DIR}/agc_fetch_top_issues.mjs" \
  --version "${online_version}" \
  --days "${DAYS}" \
  --summary-only \
  --out "${OUT_FILE}"

summary_line="$(node -e '
const fs = require("fs");
const data = JSON.parse(fs.readFileSync(process.argv[1], "utf8"));
if (!data.version || !data.crashRate?.display) process.exit(1);
process.stdout.write(`${data.version}\t${data.crashRate.display}\t${data.source.days}`);
' "${OUT_FILE}")"
IFS=$'\t' read -r version crash_rate days <<< "${summary_line}"

echo "VERSION=${version}"
echo "BUILD_VALUE=${online_version_code}"
echo "CRASH_RATE=${crash_rate}"
echo "DAYS=${days}"
echo "RESULT_FILE=${OUT_FILE}"

message="$(printf '【洋葱学园-鸿蒙端线上崩溃率统计】\n版本号：%s\n构建值：%s\n崩溃率：%s\n统计范围：过去 %s 天' \
  "${version}" "${online_version_code}" "${crash_rate}" "${days}")"
"${SCRIPT_DIR}/feishu_webhook_post.sh" --crash-webhook --text "${message}"
echo "FEISHU_CRASH_NOTIFICATION=sent"
