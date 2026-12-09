#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
AGC_SKILL_BLOCKED_STAGE="deliver_crash_fix.sh"
source "${SCRIPT_DIR}/trap_skill_blocked.sh"
source "${SCRIPT_DIR}/load_local_config.sh"
CONTEXT_FILE="${1:-${AGC_CONTEXT_FILE:-/tmp/agc_crash_fix_context.json}}"
DESCRIPTION_FILE="${2:-${AGC_MR_DESCRIPTION_FILE:-/tmp/agc_mr_description.md}}"
export AGC_CONTEXT_FILE="${CONTEXT_FILE}"

if [[ ! -f "${CONTEXT_FILE}" ]]; then
  echo "ERROR: context file not found: ${CONTEXT_FILE}" >&2
  exit 2
fi
if [[ ! -f "${DESCRIPTION_FILE}" ]]; then
  echo "ERROR: MR description file not found: ${DESCRIPTION_FILE}" >&2
  exit 2
fi

read_context() {
  node -e '
const fs = require("fs");
const value = JSON.parse(fs.readFileSync(process.argv[1], "utf8"))[process.argv[2]];
if (value === undefined || value === null) process.exit(1);
process.stdout.write(String(value));
' "${CONTEXT_FILE}" "$1"
}

worktree="$(read_context worktree)"
branch="$(read_context branch)"
target="$(read_context targetBranch)"
issue_hash="$(read_context issueHash)"
issue_id="$(read_context issueId)"
issue_title="$(read_context issueTitle)"
agc_detail_url="$(read_context agcDetailUrl)"
version="$(read_context version)"
crash_count="$(read_context crashCount)"

if [[ -z "${issue_id}" ]]; then
  echo "ERROR: AGC issue ID is missing from context" >&2
  exit 2
fi
if [[ -z "${agc_detail_url}" ]]; then
  echo "ERROR: AGC crash detail URL is missing from context" >&2
  exit 2
fi

if [[ ! -d "${worktree}/.git" && ! -f "${worktree}/.git" ]]; then
  echo "ERROR: invalid worktree: ${worktree}" >&2
  exit 2
fi

if [[ -z "${AGC_VERIFY_COMMAND:-}" ]]; then
  hvigorw="/Applications/DevEco-Studio.app/Contents/tools/hvigor/bin/hvigorw"
  deveco_node_home="/Applications/DevEco-Studio.app/Contents/tools/node"
  deveco_sdk_home="/Applications/DevEco-Studio.app/Contents/sdk"
  if [[ ! -x "${hvigorw}" ]]; then
    echo "ERROR: DevEco hvigorw not found; set AGC_VERIFY_COMMAND explicitly" >&2
    exit 3
  fi
  AGC_VERIFY_COMMAND="NODE_HOME=\"${deveco_node_home}\" DEVECO_SDK_HOME=\"${deveco_sdk_home}\" \"${hvigorw}\" assembleHap -p product=default -p buildMode=debug --no-daemon"
fi

(
  cd "${worktree}"
  bash -lc "${AGC_VERIFY_COMMAND}"
)

if [[ -z "$(git -C "${worktree}" status --porcelain)" ]]; then
  echo "ERROR: no crash fix changes found in worktree" >&2
  exit 3
fi

mr_output="$(mktemp)"
message_file="$(mktemp)"
mr_description_file="$(mktemp)"
details_file="$(mktemp)"
command_log="$(mktemp)"
cleanup() {
  rm -f "${mr_output}" "${message_file}" "${mr_description_file}" "${details_file}" "${command_log}"
}
trap 'status=$?; cleanup; agc_skill_blocked_on_exit "${status}"' EXIT

mr_results='[]'
notify_partial_failure() {
  local failed_stage="$1"
  local reason="$2"
  local attempt_dir="${HOME}/Library/Application Support/YCMathHarmony/agc-attempts"
  mkdir -p "${attempt_dir}"
  node -e '
const fs = require("fs");
const record = {
  status: "partial_failed",
  issueHash: process.argv[2],
  failedStage: process.argv[3],
  reason: process.argv[4],
  mrResults: JSON.parse(process.argv[5]),
  updatedAt: new Date().toISOString()
};
fs.writeFileSync(process.argv[1], JSON.stringify(record, null, 2));
fs.writeFileSync(process.argv[6], JSON.stringify({
  failedStage: record.failedStage,
  mrResults: record.mrResults
}, null, 2));
' "${attempt_dir}/${issue_hash}.partial.json" "${issue_hash}" "${failed_stage}" \
    "${reason}" "${mr_results}" "${details_file}"
  "${SCRIPT_DIR}/notify_crash_workflow.sh" \
    --type partial-failure \
    --context "${CONTEXT_FILE}" \
    --reason "${reason}" \
    --solution "请根据已有提交、远端分支或 MR 人工接管；Skill 不自动回滚。" \
    --details-file "${details_file}"
}

changed_files="$({
  git -C "${worktree}" diff --name-only HEAD
  git -C "${worktree}" ls-files --others --exclude-standard
} | awk 'NF && !seen[$0]++')"
if [[ -z "${changed_files}" ]]; then
  echo "ERROR: no crash fix source changes found in worktree" >&2
  exit 3
fi

while IFS= read -r file; do
  case "${file}" in
    .env|.env.*|*/.env|*/.env.*|*credentials*.json|*playwright-profile*|*.pem|*.key|\
    local.properties|*/local.properties|oh-package-lock.json5|*/oh-package-lock.json5|\
    oh_modules/*|*/oh_modules/*|build/*|*/build/*|.hvigor/*|*/.hvigor/*|\
    *.hap|*.har)
      echo "ERROR: refusing to commit generated, local, or sensitive file: ${file}" >&2
      exit 4
      ;;
  esac
done <<< "${changed_files}"

while IFS= read -r file; do
  git -C "${worktree}" add -A -- "${file}"
done <<< "${changed_files}"
changed_files="$(git -C "${worktree}" diff --cached --name-only)"
if [[ -z "${changed_files}" ]]; then
  echo "ERROR: no staged changes" >&2
  exit 3
fi

scope="${AGC_COMMIT_SCOPE:-crash}"
commit_title="fix(${scope}): 修复华为线上崩溃"
if ! git -C "${worktree}" commit -m "${commit_title}" > "${command_log}" 2>&1; then
  notify_partial_failure "commit_app" "主工程提交失败，分支：${branch}。详细错误仅保留在本地终端。"
  cat "${command_log}" >&2
  exit 5
fi
commit_sha="$(git -C "${worktree}" rev-parse HEAD)"
if ! git -C "${worktree}" push -u origin HEAD > "${command_log}" 2>&1; then
  notify_partial_failure "push_app" "主工程分支推送失败：${branch}。详细错误仅保留在本地终端。"
  cat "${command_log}" >&2
  exit 5
fi
mr_results="$(node -e '
process.stdout.write(JSON.stringify([{
  repoKey: "main-app",
  status: "pushed",
  branch: process.argv[1],
  commit: process.argv[2]
}]));
' "${branch}" "${commit_sha}")"

cp "${DESCRIPTION_FILE}" "${mr_description_file}"
printf '\n\n%s\n' "$(node "${SCRIPT_DIR}/gitlab_crash_delivery.mjs" metadata \
  --issue-id "${issue_id}" \
  --version "${version}")" >> "${mr_description_file}"

set +e
(
  cd "${worktree}"
  "${SCRIPT_DIR}/gitlab_create_mr.sh" \
    --source "${branch}" \
    --target "${target}" \
    --title "${commit_title}" \
    --description-file "${mr_description_file}"
) > "${mr_output}" 2>&1
mr_status=$?
set -e
if [[ "${mr_status}" -ne 0 ]]; then
  notify_partial_failure "create_app_mr" "主工程 MR 创建失败，远端分支：${branch}。详细错误仅保留在本地终端。"
  cat "${mr_output}" >&2
  exit 5
fi

mr_url="$(awk -F= '/^MR_URL=/{print substr($0, index($0, "=") + 1)}' "${mr_output}" | tail -n 1)"
if [[ -z "${mr_url}" ]]; then
  notify_partial_failure "create_app_mr" "主工程 MR 未返回 URL，远端分支：${branch}"
  exit 5
fi
mr_results="$(node -e '
const results = JSON.parse(process.argv[1]);
results[0].status = "created";
results[0].mrUrl = process.argv[2];
process.stdout.write(JSON.stringify(results));
' "${mr_results}" "${mr_url}")"

cat > "${message_file}" <<EOF
[线上崩溃修复] ${commit_title}
MR: ${mr_url}
分支: ${branch}
目标分支: ${target}
影响版本: ${version}
崩溃次数: ${crash_count}
崩溃摘要: ${issue_title}
AGC崩溃详情: ${agc_detail_url}
EOF

if ! "${SCRIPT_DIR}/feishu_webhook_post.sh" --file "${message_file}"; then
  notify_partial_failure "notify_success" "主工程 MR 已创建，但成功通知发送失败：${mr_url}"
  exit 5
fi

state_dir="${HOME}/Library/Application Support/YCMathHarmony/agc-processed"
mkdir -p "${state_dir}"
printf '%s\n' "${mr_url}" > "${state_dir}/${issue_hash}.mr-url"
rm -f "${HOME}/Library/Application Support/YCMathHarmony/agc-attempts/${issue_hash}.partial.json"
node "${SCRIPT_DIR}/cleanup_crash_worktrees.mjs" --context "${CONTEXT_FILE}"

echo "DONE"
echo "MR_URL=${mr_url}"
