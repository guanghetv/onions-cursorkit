#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
AGC_SKILL_BLOCKED_STAGE="deliver_cross_repo_fix.sh"
source "${SCRIPT_DIR}/trap_skill_blocked.sh"
source "${SCRIPT_DIR}/load_local_config.sh"

CONTEXT_FILE="${AGC_CONTEXT_FILE:-/tmp/agc_crash_fix_context.json}"
HAR_DESCRIPTION=""
APP_DESCRIPTION=""

usage() {
  cat <<'EOF'
Usage:
  deliver_cross_repo_fix.sh --har-description <file> --app-description <file> [--context <file>]

The integration verification recorded in context must have passed. This script
creates the HAR MR first and then the app MR. It never rolls back a successful MR.
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --context|--har-description|--app-description)
      if [[ $# -lt 2 ]]; then
        echo "ERROR: missing value for $1" >&2
        exit 2
      fi
      ;;
  esac
  case "$1" in
    --context)
      CONTEXT_FILE="${2:-}"
      shift 2
      ;;
    --har-description)
      HAR_DESCRIPTION="${2:-}"
      shift 2
      ;;
    --app-description)
      APP_DESCRIPTION="${2:-}"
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

export AGC_CONTEXT_FILE="${CONTEXT_FILE}"

if [[ ! -f "${CONTEXT_FILE}" || ! -f "${HAR_DESCRIPTION}" || ! -f "${APP_DESCRIPTION}" ]]; then
  usage >&2
  exit 2
fi

repo_json() {
  node -e '
const fs = require("fs");
const context = JSON.parse(fs.readFileSync(process.argv[1], "utf8"));
const repo = (context.repositories || []).find((item) => item.type === process.argv[2]);
if (!repo) process.exit(2);
process.stdout.write(JSON.stringify(repo));
' "${CONTEXT_FILE}" "$1"
}

json_field() {
  node -e '
const value = JSON.parse(process.argv[1])[process.argv[2]];
if (value === undefined || value === null) process.exit(2);
process.stdout.write(typeof value === "string" ? value : JSON.stringify(value));
' "$1" "$2"
}

har_json="$(repo_json har)"
app_json="$(repo_json app)"
har_key="$(json_field "${har_json}" key)"
har_worktree="$(json_field "${har_json}" worktree)"
har_branch="$(json_field "${har_json}" branch)"
har_target="$(json_field "${har_json}" targetBranch)"
har_project="$(json_field "${har_json}" projectPath)"
har_module="$(json_field "${har_json}" modulePath)"
har_package_file="$(json_field "${har_json}" packageFile)"
har_readme="$(json_field "${har_json}" readmeFile)"
har_changelog="$(json_field "${har_json}" changelogFile)"
har_package="$(node -e 'process.stdout.write(JSON.parse(process.argv[1]).packages?.[0] || "")' "${har_json}")"
har_artifact="$(json_field "${har_json}" artifactPath)"
app_worktree="$(json_field "${app_json}" worktree)"
app_branch="$(json_field "${app_json}" branch)"
app_target="$(json_field "${app_json}" targetBranch)"
app_module="$(json_field "${app_json}" modulePath)"

context_meta="$(node -e '
const fs = require("fs");
const context = JSON.parse(fs.readFileSync(process.argv[1], "utf8"));
if (context.mode !== "cross_repo" || context.verification?.status !== "passed" || !context.harVersion?.next) {
  process.exit(3);
}
process.stdout.write(JSON.stringify({
  issueHash: context.issueHash,
  issueId: context.issueId,
  issueTitle: context.issueTitle,
  version: context.version,
  crashCount: context.crashCount,
  agcDetailUrl: context.agcDetailUrl,
  nextHarVersion: context.harVersion.next,
  apiChange: Boolean(context.harVersion.apiChange),
  harState: context.verification.harState,
  appState: context.verification.appState
}));
' "${CONTEXT_FILE}")" || {
  echo "ERROR: cross-repository verification or HAR version plan is missing" >&2
  exit 3
}
next_har_version="$(json_field "${context_meta}" nextHarVersion)"
api_change="$(json_field "${context_meta}" apiChange)"
verified_har_state="$(json_field "${context_meta}" harState)"
verified_app_state="$(json_field "${context_meta}" appState)"
current_har_state="$(node "${SCRIPT_DIR}/git_worktree_fingerprint.mjs" --repo "${har_worktree}")"
current_app_state="$(node "${SCRIPT_DIR}/git_worktree_fingerprint.mjs" --repo "${app_worktree}")"
if [[ "${verified_har_state}" != "${current_har_state}" || "${verified_app_state}" != "${current_app_state}" ]]; then
  echo "ERROR: HAR or app changes differ from the state that passed integration verification" >&2
  exit 3
fi

actual_har_version="$(node "${SCRIPT_DIR}/har_version.mjs" read \
  --file "${har_worktree}/${har_package_file}")"
if [[ "${actual_har_version}" != "${next_har_version}" ]]; then
  echo "ERROR: HAR package version ${actual_har_version} does not match planned version ${next_har_version}" >&2
  exit 3
fi
node "${SCRIPT_DIR}/har_version.mjs" verify-docs \
  --worktree "${har_worktree}" \
  --readme "${har_readme}" \
  --changelog "${har_changelog}" \
  --version "${next_har_version}"

har_changed_files="$(git -C "${har_worktree}" diff --name-only "origin/${har_target}")"
for required_doc in "${har_readme}" "${har_changelog}"; do
  if ! printf '%s\n' "${har_changed_files}" | rg -Fx "${required_doc}" >/dev/null; then
    echo "ERROR: required HAR document was not modified: ${required_doc}" >&2
    exit 3
  fi
done
if [[ "${api_change}" != "true" ]] &&
  git -C "${har_worktree}" diff "origin/${har_target}" -- \
    "${har_module}" ":(exclude)${har_module}/BuildProfile.ets" |
    rg '^[+-].*\b(export|public)\b' >/dev/null; then
  echo "ERROR: possible public API change detected; review it and regenerate the major version with --api-change" >&2
  exit 3
fi

if [[ -z "$(git -C "${har_worktree}" status --porcelain)" ]]; then
  echo "ERROR: no HAR changes found" >&2
  exit 3
fi
if [[ -z "$(git -C "${app_worktree}" status --porcelain)" ]]; then
  echo "ERROR: no app changes found" >&2
  exit 3
fi
node "${SCRIPT_DIR}/har_version.mjs" find-app-dependencies \
  --root "${app_worktree}" \
  --package "${har_package}" | node -e '
let input = "";
process.stdin.on("data", (chunk) => input += chunk);
process.stdin.on("end", () => {
  const dependencies = JSON.parse(input);
  const expected = process.argv[1];
  if (!dependencies.length || dependencies.some((item) => item.version !== expected)) {
    console.error(`ERROR: all effective app declarations for the HAR must use ${expected}`);
    for (const item of dependencies) console.error(`- ${item.file}: ${item.version}`);
    process.exit(3);
  }
});
' "${next_har_version}"

app_origin="$(git -C "${app_worktree}" remote get-url origin)"
app_project="$(node -e '
const value = process.argv[1];
const ssh = /^git@[^:]+:(.+?)(?:\.git)?$/.exec(value);
const https = /^https?:\/\/[^/]+\/(.+?)(?:\.git)?$/.exec(value);
const project = ssh?.[1] || https?.[1];
if (!project) process.exit(2);
process.stdout.write(project);
' "${app_origin}")"

mr_check_file="$(mktemp)"
har_desc_file="$(mktemp)"
app_desc_file="$(mktemp)"
mr_output="$(mktemp)"
details_file="$(mktemp)"
message_file="$(mktemp)"
command_log="$(mktemp)"
cleanup() {
  rm -f "${mr_check_file}" "${har_desc_file}" "${app_desc_file}" "${mr_output}" \
    "${details_file}" "${message_file}" "${command_log}"
}
trap 'status=$?; cleanup; agc_skill_blocked_on_exit "${status}"' EXIT

check_module_mrs() {
  local project="$1"
  local target="$2"
  shift 2
  local args=()
  local module_path
  for module_path in "$@"; do
    args+=(--module-path "${module_path}")
  done
  set +e
  node "${SCRIPT_DIR}/gitlab_check_module_mrs.mjs" \
    --project "${project}" \
    --target "${target}" \
    "${args[@]}" > "${mr_check_file}"
  local status=$?
  set -e
  if [[ "${status}" -eq 3 ]]; then
    "${SCRIPT_DIR}/notify_crash_workflow.sh" \
      --type mr-blocked \
      --context "${CONTEXT_FILE}" \
      --reason "交付前发现同模块未合并 MR" \
      --solution "请人工处理冲突 MR 后重新执行；本次未提交任何新 MR。" \
      --details-file "${mr_check_file}"
    exit 3
  elif [[ "${status}" -ne 0 ]]; then
    echo "ERROR: failed to inspect open MRs for ${project}" >&2
    exit "${status}"
  fi
}

check_module_mrs "${har_project}" "${har_target}" "${har_module}"

app_scopes=()
while IFS= read -r changed_file; do
  if [[ "${changed_file}" =~ ^(features|commons|product)/[^/]+/ ]]; then
    app_scopes+=("$(printf '%s' "${changed_file}" | cut -d/ -f1-2)")
  else
    app_scopes+=("${changed_file}")
  fi
done < <(
  {
    git -C "${app_worktree}" diff --name-only --no-renames HEAD
    git -C "${app_worktree}" ls-files --others --exclude-standard
  } | sort -u
)
check_module_mrs "${app_project}" "${app_target}" "${app_scopes[@]}"

stage_repo() {
  local worktree="$1"
  local expected_state="$2"
  local kind="$3"
  shift 3
  local allowed_scopes=("$@")
  local current_state
  current_state="$(node "${SCRIPT_DIR}/git_worktree_fingerprint.mjs" --repo "${worktree}")"
  if [[ "${current_state}" != "${expected_state}" ]]; then
    echo "ERROR: worktree changed after integration verification: ${worktree}" >&2
    exit 3
  fi
  local changed_files
  changed_files="$(
    {
      git -C "${worktree}" diff --name-only --no-renames HEAD
      git -C "${worktree}" ls-files --others --exclude-standard
    } | sort -u
  )"
  if [[ -z "${changed_files}" ]]; then
    echo "ERROR: no changes in ${worktree}" >&2
    exit 3
  fi
  while IFS= read -r file; do
    case "${file}" in
      .env|.env.*|.npmrc|.ohpmrc|local.properties|*credentials*.json|*playwright-profile*|\
      *.pem|*.key|*.p12|*.pfx|*.jks|*.keystore|*oh_modules/*|*oh-package-lock.json5|\
      build/*|*/build/*|.hvigor/*|*/.hvigor/*)
        echo "ERROR: refusing to commit generated or sensitive file: ${file}" >&2
        exit 4
        ;;
    esac
    if [[ "${kind}" == "har" && "${file}" == "${har_artifact}" ]]; then
      echo "ERROR: refusing to commit generated HAR artifact: ${file}" >&2
      exit 4
    fi
    local allowed=false
    local scope
    for scope in "${allowed_scopes[@]}"; do
      if [[ "${scope}" == "." || "${file}" == "${scope}" || "${file}" == "${scope}/"* ]]; then
        allowed=true
        break
      fi
    done
    if [[ "${allowed}" != "true" ]]; then
      echo "ERROR: refusing to commit file outside approved ${kind} scopes: ${file}" >&2
      exit 4
    fi
    if [[ -f "${worktree}/${file}" ]] && rg -n 'file:/' "${worktree}/${file}" >/dev/null 2>&1; then
      echo "ERROR: refusing to commit a local absolute HAR dependency: ${file}" >&2
      exit 4
    fi
  done <<< "${changed_files}"
  git -C "${worktree}" add -A
  local expected_tree
  local staged_tree
  expected_tree="$(node -e 'process.stdout.write(JSON.parse(process.argv[1]).tree)' "${expected_state}")"
  staged_tree="$(git -C "${worktree}" write-tree)"
  if [[ "${staged_tree}" != "${expected_tree}" ]]; then
    echo "ERROR: staged tree differs from the integration-verified tree: ${worktree}" >&2
    exit 3
  fi
}

app_dependency_files_json="$(node "${SCRIPT_DIR}/har_version.mjs" find-app-dependencies \
  --root "${app_worktree}" \
  --package "${har_package}" | node -e '
let input = "";
process.stdin.on("data", (chunk) => input += chunk);
process.stdin.on("end", () => {
  const files = [...new Set(JSON.parse(input).map((item) => item.file))];
  process.stdout.write(JSON.stringify(files));
});
')"
app_allowed_scopes=("${app_module}")
while IFS= read -r dependency_file; do
  app_allowed_scopes+=("${dependency_file}")
done < <(node -e 'for (const file of JSON.parse(process.argv[1])) console.log(file)' "${app_dependency_files_json}")

stage_repo "${har_worktree}" "${verified_har_state}" "har" \
  "${har_module}" "${har_package_file}" "${har_readme}" "${har_changelog}"
stage_repo "${app_worktree}" "${verified_app_state}" "app" "${app_allowed_scopes[@]}"

har_title="fix(${har_key}): 修复华为线上崩溃"
app_title="fix(crash): 适配 ${har_package} ${next_har_version}"
cp "${HAR_DESCRIPTION}" "${har_desc_file}"
printf '\n\n## 关联主工程\n\n- 分支：`%s`\n- 目标 HAR 版本：`%s`\n' \
  "${app_branch}" "${next_har_version}" >> "${har_desc_file}"
metadata_comment="$(node "${SCRIPT_DIR}/gitlab_crash_delivery.mjs" metadata \
  --issue-id "$(json_field "${context_meta}" issueId)" \
  --version "$(json_field "${context_meta}" version)")"
printf '\n%s\n' "${metadata_comment}" >> "${har_desc_file}"

mr_results='[]'
notify_partial_failure() {
  local failed_stage="$1"
  local reason="$2"
  node -e '
const fs = require("fs");
fs.writeFileSync(process.argv[1], JSON.stringify({
  failedStage: process.argv[2],
  mrResults: JSON.parse(process.argv[3])
}, null, 2));
' "${details_file}" "${failed_stage}" "${mr_results}"
  local attempt_dir="${HOME}/Library/Application Support/YCMathHarmony/agc-attempts"
  local attempt_issue_hash
  attempt_issue_hash="$(json_field "${context_meta}" issueHash)"
  mkdir -p "${attempt_dir}"
  node -e '
const fs = require("fs");
fs.writeFileSync(process.argv[1], JSON.stringify({
  status: "partial_failed",
  issueHash: process.argv[2],
  failedStage: process.argv[3],
  reason: process.argv[4],
  mrResults: JSON.parse(process.argv[5]),
  updatedAt: new Date().toISOString()
}, null, 2));
' "${attempt_dir}/${attempt_issue_hash}.partial.json" "${attempt_issue_hash}" \
    "${failed_stage}" "${reason}" "${mr_results}"
  "${SCRIPT_DIR}/notify_crash_workflow.sh" \
    --type partial-failure \
    --context "${CONTEXT_FILE}" \
    --reason "${reason}" \
    --solution "Skill 不执行回滚或重试，请根据已创建 MR、分支和错误信息人工接管。" \
    --details-file "${details_file}"
}

if ! git -C "${har_worktree}" commit -m "${har_title}" > "${command_log}" 2>&1; then
  notify_partial_failure "commit_har" "HAR 提交失败，分支：${har_branch}。详细错误仅保留在本地终端。"
  cat "${command_log}" >&2
  exit 5
fi
if ! git -C "${har_worktree}" push -u origin HEAD > "${command_log}" 2>&1; then
  notify_partial_failure "push_har" "HAR 分支推送失败：${har_branch}。详细错误仅保留在本地终端。"
  cat "${command_log}" >&2
  exit 5
fi
set +e
(
  cd "${har_worktree}"
  "${SCRIPT_DIR}/gitlab_create_mr.sh" \
    --source "${har_branch}" \
    --target "${har_target}" \
    --title "${har_title}" \
    --description-file "${har_desc_file}"
) > "${mr_output}" 2>&1
har_mr_status=$?
set -e
if [[ "${har_mr_status}" -ne 0 ]]; then
  notify_partial_failure "create_har_mr" "HAR MR 创建失败，分支：${har_branch}。详细错误仅保留在本地终端。"
  cat "${mr_output}" >&2
  exit 5
fi
har_mr_url="$(awk -F= '/^MR_URL=/{print substr($0, index($0, "=") + 1)}' "${mr_output}" | tail -n 1)"
if [[ -z "${har_mr_url}" ]]; then
  notify_partial_failure "create_har_mr" "HAR MR 未返回 URL"
  exit 5
fi
mr_results="$(node -e '
process.stdout.write(JSON.stringify([{ repoKey: process.argv[1], status: "created", mrUrl: process.argv[2] }]));
' "${har_key}" "${har_mr_url}")"

cp "${APP_DESCRIPTION}" "${app_desc_file}"
printf '\n\n## HAR 依赖\n\n- HAR MR：%s\n- 正式版本：`%s`\n- 后续由人工审核、构建并发布 HAR 后再合并本 MR。\n' \
  "${har_mr_url}" "${next_har_version}" >> "${app_desc_file}"
printf '\n%s\n' "${metadata_comment}" >> "${app_desc_file}"

if ! git -C "${app_worktree}" commit -m "${app_title}" > "${command_log}" 2>&1; then
  notify_partial_failure "commit_app" "主工程提交失败，分支：${app_branch}。详细错误仅保留在本地终端。"
  cat "${command_log}" >&2
  exit 5
fi
if ! git -C "${app_worktree}" push -u origin HEAD > "${command_log}" 2>&1; then
  notify_partial_failure "push_app" "主工程分支推送失败：${app_branch}。详细错误仅保留在本地终端。"
  cat "${command_log}" >&2
  exit 5
fi
set +e
(
  cd "${app_worktree}"
  "${SCRIPT_DIR}/gitlab_create_mr.sh" \
    --source "${app_branch}" \
    --target "${app_target}" \
    --title "${app_title}" \
    --description-file "${app_desc_file}"
) > "${mr_output}" 2>&1
app_mr_status=$?
set -e
if [[ "${app_mr_status}" -ne 0 ]]; then
  notify_partial_failure "create_app_mr" "主工程 MR 创建失败，分支：${app_branch}。详细错误仅保留在本地终端。"
  cat "${mr_output}" >&2
  exit 5
fi
app_mr_url="$(awk -F= '/^MR_URL=/{print substr($0, index($0, "=") + 1)}' "${mr_output}" | tail -n 1)"
if [[ -z "${app_mr_url}" ]]; then
  notify_partial_failure "create_app_mr" "主工程 MR 未返回 URL"
  exit 5
fi
mr_results="$(node -e '
const results = JSON.parse(process.argv[1]);
results.push({ repoKey: "main-app", status: "created", mrUrl: process.argv[2] });
process.stdout.write(JSON.stringify(results));
' "${mr_results}" "${app_mr_url}")"

gitlab_token="${GITLAB_TOKEN:-}"
if [[ -z "${gitlab_token}" ]] && command -v security >/dev/null 2>&1; then
  gitlab_token="$(security find-generic-password -a "$USER" -s "YCMathHarmony GitLab Token" -w 2>/dev/null || true)"
fi
har_mr_iid="${har_mr_url##*/}"
encoded_har_project="$(node -e 'process.stdout.write(encodeURIComponent(process.argv[1]))' "${har_project}")"
gitlab_api="${GITLAB_SCHEME:-https}://${GITLAB_HOST:-gitlab.yc345.tv}/api/v4"
if [[ -z "${gitlab_token}" ]] || ! curl -sS --fail-with-body -X POST \
    -H "PRIVATE-TOKEN: ${gitlab_token}" \
    --data-urlencode "body=关联主工程 MR：${app_mr_url}" \
    "${gitlab_api}/projects/${encoded_har_project}/merge_requests/${har_mr_iid}/notes" >/dev/null; then
  notify_partial_failure "link_merge_requests" "两个 MR 已创建，但无法在 HAR MR 中回填主工程 MR 链接"
  exit 5
fi

node -e '
const fs = require("fs");
const file = process.argv[1];
const context = JSON.parse(fs.readFileSync(file, "utf8"));
context.mrResults = JSON.parse(process.argv[2]);
fs.writeFileSync(file, JSON.stringify(context, null, 2));
' "${CONTEXT_FILE}" "${mr_results}"

cat > "${message_file}" <<EOF
[线上崩溃跨仓修复]
HAR MR: ${har_mr_url}
主工程 MR: ${app_mr_url}
HAR 正式版本: ${next_har_version}
影响版本: $(json_field "${context_meta}" version)
崩溃摘要: $(json_field "${context_meta}" issueTitle)
后续说明: Skill 工作已完成；HAR 审核、人工构建发布及主工程合并由人工或其他 Skill 接管。
AGC崩溃详情: $(json_field "${context_meta}" agcDetailUrl)
EOF
"${SCRIPT_DIR}/feishu_webhook_post.sh" --file "${message_file}"

state_dir="${HOME}/Library/Application Support/YCMathHarmony/agc-processed"
mkdir -p "${state_dir}"
issue_hash="$(json_field "${context_meta}" issueHash)"
node -e '
const fs = require("fs");
fs.writeFileSync(process.argv[1], JSON.stringify({
  status: "delivered",
  issueHash: process.argv[2],
  mrResults: JSON.parse(process.argv[3]),
  deliveredAt: new Date().toISOString()
}, null, 2));
' "${state_dir}/${issue_hash}.json" "${issue_hash}" "${mr_results}"
rm -f "${HOME}/Library/Application Support/YCMathHarmony/agc-attempts/${issue_hash}.partial.json"
node "${SCRIPT_DIR}/cleanup_crash_worktrees.mjs" --context "${CONTEXT_FILE}"

echo "DELIVERED"
echo "HAR_MR_URL=${har_mr_url}"
echo "APP_MR_URL=${app_mr_url}"
