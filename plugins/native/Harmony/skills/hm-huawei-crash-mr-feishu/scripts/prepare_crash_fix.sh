#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
AGC_SKILL_BLOCKED_STAGE="prepare_crash_fix.sh"
source "${SCRIPT_DIR}/trap_skill_blocked.sh"

REQUESTED_VERSION=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --version)
      REQUESTED_VERSION="${2:-}"
      shift 2
      ;;
    -h|--help)
      echo "Usage: prepare_crash_fix.sh [--version <versionName>]"
      exit 0
      ;;
    *)
      echo "ERROR: unknown argument: $1" >&2
      exit 2
      ;;
  esac
done

source "${SCRIPT_DIR}/load_local_config.sh"
# Skill lives outside the app repo; resolve YCMathHarmony from env or cwd.
if [[ -n "${AGC_REPO_ROOT:-}" ]]; then
  REPO_ROOT="${AGC_REPO_ROOT}"
elif [[ -n "${YCMATH_HARMONY_ROOT:-}" ]]; then
  REPO_ROOT="${YCMATH_HARMONY_ROOT}"
else
  REPO_ROOT="$(git rev-parse --show-toplevel 2>/dev/null || true)"
fi
if [[ -z "${REPO_ROOT}" || ( ! -d "${REPO_ROOT}/.git" && ! -f "${REPO_ROOT}/.git" ) ]]; then
  echo "ERROR: cannot resolve YCMathHarmony repo root. Open the app workspace as cwd, or set AGC_REPO_ROOT / YCMATH_HARMONY_ROOT." >&2
  exit 2
fi
if [[ "${REPO_ROOT}" == */nativeskills ]]; then
  echo "ERROR: resolved repo root is nativeskills (${REPO_ROOT}). Run from YCMathHarmony workspace or set AGC_REPO_ROOT." >&2
  exit 2
fi
TASK_STARTED_EPOCH="$(date +%s)"
RUN_ID="$(date +%s)-$$"
REPORT_FILE="${AGC_REPORT_FILE:-/tmp/agc_top_issues_${RUN_ID}.json}"
CONTEXT_FILE="${AGC_CONTEXT_FILE:-/tmp/agc_crash_fix_context.json}"
export AGC_CONTEXT_FILE="${CONTEXT_FILE}"
TARGET_BRANCH="${AGC_TARGET_BRANCH:-develop}"
WORKTREE_ROOT="${REPO_ROOT}/.cursor/worktrees"
PROCESSED_DIR="${HOME}/Library/Application Support/YCMathHarmony/agc-processed"
SKIPPED_DIR="${HOME}/Library/Application Support/YCMathHarmony/agc-skipped"
ATTEMPT_DIR="${HOME}/Library/Application Support/YCMathHarmony/agc-attempts"

command -v node >/dev/null 2>&1 || {
  echo "ERROR: node is required" >&2
  exit 2
}

mkdir -p "${WORKTREE_ROOT}"

if [[ -n "${REQUESTED_VERSION}" ]]; then
  target_version="${REQUESTED_VERSION}"
else
  online_version_json="$(node "${SCRIPT_DIR}/agc_get_online_version.mjs")"
  target_version="$(node -e '
const value = JSON.parse(process.argv[1]).versionName;
if (!value) process.exit(1);
process.stdout.write(String(value));
' "${online_version_json}")"
fi

origin_url="$(git -C "${REPO_ROOT}" remote get-url origin)"
main_project="$(node -e '
const value = process.argv[1];
const ssh = /^[^@]+@[^:]+:(.+)$/.exec(value);
let project = ssh?.[1] || "";
if (!project && /^https?:\/\//.test(value)) {
  project = new URL(value).pathname.replace(/^\/+/, "");
}
project = project.replace(/\.git$/, "").replace(/\/+$/, "");
if (!project) process.exit(1);
process.stdout.write(project);
' "${origin_url}")"

git -C "${REPO_ROOT}" fetch origin "${TARGET_BRANCH}" --tags
online_tag="TAG_V${target_version}"
online_ref="refs/tags/${online_tag}"
if ! git -C "${REPO_ROOT}" show-ref --verify --quiet "${online_ref}"; then
  echo "ERROR: online source tag does not exist: ${online_tag}" >&2
  exit 3
fi

rm -f "${CONTEXT_FILE}" "${REPORT_FILE}"
node "${SCRIPT_DIR}/agc_fetch_top_issues.mjs" \
  --version "${target_version}" \
  --days 7 \
  --top 5 \
  --with-stacks \
  --processed-dir "${PROCESSED_DIR}" \
  --skipped-dir "${SKIPPED_DIR}" \
  --gitlab-project "${main_project}" \
  --gitlab-target "${TARGET_BRANCH}" \
  --git-repo "${REPO_ROOT}" \
  --online-ref "${online_ref}" \
  --out "${REPORT_FILE}"
if ! node "${SCRIPT_DIR}/validate_crash_report.mjs" \
  --report "${REPORT_FILE}" \
  --version "${target_version}" \
  --minimum-epoch "${TASK_STARTED_EPOCH}"; then
  rm -f "${REPORT_FILE}" "${CONTEXT_FILE}"
  echo "ERROR: live crash report validation failed" >&2
  exit 3
fi

selection_json="$(node "${SCRIPT_DIR}/select_unprocessed_issue.mjs" \
  --report "${REPORT_FILE}" \
  --processed-dir "${PROCESSED_DIR}" \
  --skipped-dir "${SKIPPED_DIR}")"
selection_status="$(node -e 'process.stdout.write(JSON.parse(process.argv[1]).status)' "${selection_json}")"

if [[ "${selection_status}" == "all_processed" ]]; then
  skipped_ranks="$(node -e '
const value = JSON.parse(process.argv[1]);
process.stdout.write(value.skipped.map((item) => `Top${item.rank}`).join(", "));
' "${selection_json}")"
  "${SCRIPT_DIR}/notify_all_processed.sh" \
    --report "${REPORT_FILE}" \
    --selection-json "${selection_json}"
  echo "NO_UNPROCESSED_ISSUE=true"
  echo "ALL_TOP_5_PROCESSED=${skipped_ranks}"
  echo "REPORT_FILE=${REPORT_FILE}"
  echo "FEISHU_ALL_PROCESSED_NOTIFICATION=sent"
  exit 0
fi
if [[ "${selection_status}" == "no_issues" ]]; then
  message="$(printf '【鸿蒙线上崩溃检查完成：过去 7 天无崩溃】\n影响版本：%s\n统计范围：过去 7 天\n处理结果：AGC 未返回崩溃问题，本次无需创建分支和 MR。' \
    "${target_version}")"
  "${SCRIPT_DIR}/feishu_webhook_post.sh" --text "${message}"
  echo "NO_UNPROCESSED_ISSUE=true"
  echo "NO_CRASH_ISSUES=true"
  echo "FEISHU_NO_CRASH_NOTIFICATION=sent"
  exit 0
fi
if [[ "${selection_status}" == "missing_stack" ]]; then
  missing_rank="$(node -e 'process.stdout.write(String(JSON.parse(process.argv[1]).rank))' "${selection_json}")"
  echo "ERROR: Top${missing_rank} issue stack is missing" >&2
  exit 1
fi
if [[ "${selection_status}" != "selected" ]]; then
  echo "ERROR: unexpected issue selection status: ${selection_status}" >&2
  exit 1
fi

issue_meta="$(node -e '
const selection = JSON.parse(process.argv[1]);
const issue = selection.issue;
const hash = selection.hash;
const raw = String(issue.title || issue.id || "crash")
  .toLowerCase()
  .replace(/[^a-z0-9]+/g, "-")
  .replace(/^-+|-+$/g, "")
  .slice(0, 32) || "crash";
process.stdout.write(JSON.stringify({
  hash,
  rank: selection.rank,
  skippedRanks: selection.skipped.map((item) => item.rank),
  slug: raw,
  title: issue.title || "未知崩溃",
  version: issue.version || "",
  crashCount: issue.crashCount || 0,
  issueId: issue.id || "",
  agcDetailUrl: issue.agcDetailUrl || ""
}));
' "${selection_json}")"

issue_hash="$(node -e 'process.stdout.write(JSON.parse(process.argv[1]).hash)' "${issue_meta}")"
issue_slug="$(node -e 'process.stdout.write(JSON.parse(process.argv[1]).slug)' "${issue_meta}")"
branch="fix/huawei-crash/${issue_slug}-${issue_hash}"
worktree="${WORKTREE_ROOT}/${issue_hash}"
online_source="${WORKTREE_ROOT}/${issue_hash}-online-${target_version}"
processed_file="${PROCESSED_DIR}/${issue_hash}.mr-url"
processed_json="${PROCESSED_DIR}/${issue_hash}.json"
partial_file="${ATTEMPT_DIR}/${issue_hash}.partial.json"

notify_prepare_blocker() {
  local reason="$1"
  local message
  message="$(node -e '
const meta = JSON.parse(process.argv[1]);
process.stdout.write([
  "【鸿蒙线上崩溃处理暂停：存在上次交付状态】",
  `影响版本：${meta.version || "未知"}`,
  `崩溃摘要：${meta.title || "未知"}`,
  `原因：${process.argv[2]}`,
  "建议方案：请人工检查已有分支或 MR，处理后再重新执行本 Skill。",
  `AGC崩溃详情：${meta.agcDetailUrl || ""}`
].join("\n"));
' "${issue_meta}" "${reason}")"
  "${SCRIPT_DIR}/feishu_webhook_post.sh" --text "${message}"
  echo "FEISHU_BLOCKED_NOTIFICATION=sent"
}

if [[ -f "${partial_file}" ]]; then
  partial_message="$(node -e '
const fs = require("fs");
const meta = JSON.parse(process.argv[1]);
const partial = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const lines = [
  "【鸿蒙线上崩溃处理暂停：上次跨仓交付未完成】",
  `影响版本：${meta.version || "未知"}`,
  `崩溃摘要：${meta.title || "未知"}`,
  `失败阶段：${partial.failedStage || "未知"}`,
  `原因：${partial.reason || "未知"}`,
];
for (const result of partial.mrResults || []) {
  lines.push(`${result.repoKey || "仓库"} MR：${result.mrUrl || result.status || "未创建"}`);
}
lines.push("建议方案：Skill 不自动补偿，请人工处理已有分支或 MR 后再重新执行。");
if (meta.agcDetailUrl) lines.push(`AGC崩溃详情：${meta.agcDetailUrl}`);
process.stdout.write(lines.join("\n"));
' "${issue_meta}" "${partial_file}")"
  "${SCRIPT_DIR}/feishu_webhook_post.sh" --text "${partial_message}"
  echo "FEISHU_BLOCKED_NOTIFICATION=sent"
  echo "ERROR: previous cross-repository delivery is incomplete: ${partial_file}" >&2
  exit 3
fi

if [[ -f "${processed_file}" || -f "${processed_json}" ]]; then
  delivered_record="${processed_file}"
  [[ -f "${processed_json}" ]] && delivered_record="${processed_json}"
  echo "ERROR: this crash was already delivered: $(<"${delivered_record}")" >&2
  exit 3
fi

git -C "${REPO_ROOT}" fetch origin "${TARGET_BRANCH}"
# shellcheck source=discard_unpushed_fix_checkout.sh
source "${SCRIPT_DIR}/discard_unpushed_fix_checkout.sh"

if git -C "${REPO_ROOT}" show-ref --verify --quiet "refs/remotes/origin/${branch}"; then
  notify_prepare_blocker "远端已存在同一崩溃修复分支：${branch}"
  echo "ERROR: remote branch already exists for this crash: ${branch}" >&2
  exit 3
fi

discard_unpushed_fix_checkout "${REPO_ROOT}" "${worktree}" "${branch}"
discard_unpushed_fix_checkout "${REPO_ROOT}" "${online_source}"

git -C "${REPO_ROOT}" worktree add --detach "${online_source}" "${online_ref}"
git -C "${REPO_ROOT}" worktree add -b "${branch}" "${worktree}" "origin/${TARGET_BRANCH}"

if [[ -f "${REPO_ROOT}/local.properties" ]]; then
  cp "${REPO_ROOT}/local.properties" "${worktree}/local.properties"
elif [[ -d "${HOME}/Library/Huawei/Sdk" ]]; then
  printf 'sdk.dir=%s\n' "${HOME}/Library/Huawei/Sdk" > "${worktree}/local.properties"
fi

node -e '
const fs = require("fs");
const meta = JSON.parse(process.argv[1]);
const context = {
  issueHash: meta.hash,
  issueRank: meta.rank,
  issueId: meta.issueId,
  issueTitle: meta.title,
  agcDetailUrl: meta.agcDetailUrl,
  version: meta.version,
  crashCount: meta.crashCount,
  branch: process.argv[2],
  targetBranch: process.argv[3],
  worktree: process.argv[4],
  reportFile: process.argv[5],
  onlineRef: process.argv[9],
  onlineSourceRoot: process.argv[10],
  mode: "single_repo",
  moduleScope: "",
  repositories: [{
    key: "main-app",
    type: "app",
    gitUrl: process.argv[7],
    repoRoot: process.argv[8],
    worktree: process.argv[4],
    branch: process.argv[2],
    targetBranch: process.argv[3],
    modulePath: "",
    status: "prepared"
  }],
  buildOrder: ["main-app"],
  mrResults: []
};
fs.writeFileSync(process.argv[6], JSON.stringify(context, null, 2));
' "${issue_meta}" "${branch}" "${TARGET_BRANCH}" "${worktree}" "${REPORT_FILE}" "${CONTEXT_FILE}" \
  "${origin_url}" "${REPO_ROOT}" "${online_ref}" "${online_source}"

echo "CONTEXT_FILE=${CONTEXT_FILE}"
echo "ONLINE_SOURCE_PATH=${online_source}"
echo "ONLINE_SOURCE_REF=${online_ref}"
echo "WORKTREE_PATH=${worktree}"
echo "SOURCE_BRANCH=${branch}"
echo "TARGET_BRANCH=${TARGET_BRANCH}"
echo "REPORT_FILE=${REPORT_FILE}"
echo "ISSUE_RANK=$(node -e 'process.stdout.write(String(JSON.parse(process.argv[1]).rank))' "${issue_meta}")"
echo "SKIPPED_PROCESSED_RANKS=$(node -e 'process.stdout.write(JSON.parse(process.argv[1]).skippedRanks.join(","))' "${issue_meta}")"
