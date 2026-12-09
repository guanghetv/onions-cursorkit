#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONTEXT=""
APP_DESCRIPTION=""
HAR_DESCRIPTION=""

usage() {
  cat <<'EOF'
Usage:
  deliver_bug_fix.sh --context <file> --app-description <file> \
    [--har-description <file>]
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --context) CONTEXT="${2:-}"; shift 2 ;;
    --app-description) APP_DESCRIPTION="${2:-}"; shift 2 ;;
    --har-description) HAR_DESCRIPTION="${2:-}"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "ERROR: unknown argument: $1" >&2; usage >&2; exit 2 ;;
  esac
done

if [[ ! -f "${CONTEXT}" || ! -f "${APP_DESCRIPTION}" ]]; then
  usage >&2
  exit 2
fi

node "${SCRIPT_DIR}/gitlab_bug_state.mjs" restore-partial --context "${CONTEXT}" >/dev/null

context_summary="$(node -e '
const fs = require("fs");
const c = JSON.parse(fs.readFileSync(process.argv[1], "utf8"));
const app = (c.repositories || []).find((repo) => repo.type === "app");
const har = (c.repositories || []).find((repo) => repo.type === "har");
if (!c.selected?.id || !app || c.verification?.status !== "passed") process.exit(2);
process.stdout.write(JSON.stringify({
  bugId: c.selected.id,
  title: c.selected.title || "",
  projectKey: c.source?.projectKey || "",
  app,
  har,
  verification: c.verification,
  delivery: c.delivery || {}
}));
' "${CONTEXT}")" || {
  echo "ERROR: context must contain a selected BUG, app repository and passed verification" >&2
  exit 3
}

has_har="$(node -e 'process.stdout.write(JSON.parse(process.argv[1]).har ? "true" : "false")' "${context_summary}")"
if [[ "${has_har}" == "true" && ! -f "${HAR_DESCRIPTION}" ]]; then
  echo "ERROR: cross-repository delivery requires --har-description" >&2
  exit 2
fi

bug_id="$(node -e 'process.stdout.write(String(JSON.parse(process.argv[1]).bugId))' "${context_summary}")"
project_key="$(node -e 'process.stdout.write(String(JSON.parse(process.argv[1]).projectKey))' "${context_summary}")"
bug_title="$(node -e 'process.stdout.write(String(JSON.parse(process.argv[1]).title))' "${context_summary}")"
state_dir="${HOME}/Library/Application Support/YCMathHarmony/iteration-bug-attempts"
mkdir -p "${state_dir}"
partial_file="${state_dir}/${bug_id}.partial.json"

repo_field() {
  node -e '
const summary = JSON.parse(process.argv[1]);
const repo = summary[process.argv[2]];
const value = repo?.[process.argv[3]];
if (value === undefined || value === null) process.exit(2);
process.stdout.write(typeof value === "string" ? value : JSON.stringify(value));
' "${context_summary}" "$1" "$2"
}

result_for_type() {
  node -e '
const fs = require("fs");
const c = JSON.parse(fs.readFileSync(process.argv[1], "utf8"));
const result = (c.delivery?.mrResults || []).find((item) => item.type === process.argv[2]);
if (result?.status === "created" && result.mrUrl) process.stdout.write(result.mrUrl);
' "${CONTEXT}" "$1"
}

result_json_for_type() {
  node -e '
const fs = require("fs");
const c = JSON.parse(fs.readFileSync(process.argv[1], "utf8"));
const result = (c.delivery?.mrResults || []).find((item) => item.type === process.argv[2]);
process.stdout.write(JSON.stringify(result || {}));
' "${CONTEXT}" "$1"
}

record_result() {
  local type="$1"
  local status="$2"
  local branch="$3"
  local commit="$4"
  local mr_url="${5:-}"
  node - "${CONTEXT}" "${type}" "${status}" "${branch}" "${commit}" "${mr_url}" <<'NODE'
const fs = require('fs');
const [file, type, status, branch, commit, mrUrl] = process.argv.slice(2);
const context = JSON.parse(fs.readFileSync(file, 'utf8'));
context.delivery ||= {};
context.delivery.mrResults ||= [];
const next = { type, status, branch, commit, mrUrl, updatedAt: new Date().toISOString() };
const index = context.delivery.mrResults.findIndex((item) => item.type === type);
if (index >= 0) context.delivery.mrResults[index] = next;
else context.delivery.mrResults.push(next);
context.delivery.status = status === 'created' ? 'in_progress' : 'partial_failed';
fs.writeFileSync(file, `${JSON.stringify(context, null, 2)}\n`, { mode: 0o600 });
NODE
}

notify_partial() {
  local reason="$1"
  cp "${CONTEXT}" "${partial_file}"
  node "${SCRIPT_DIR}/notify_iteration_bug.mjs" \
    --type partial-failure \
    --context "${CONTEXT}" \
    --reason "${reason}"
}

validate_verified_state() {
  local type="$1"
  local worktree="$2"
  local expected
  if [[ "${type}" == "har" ]]; then
    expected="$(node -e 'process.stdout.write(JSON.stringify(JSON.parse(process.argv[1]).verification.harState))' "${context_summary}")"
  else
    expected="$(node -e 'process.stdout.write(JSON.stringify(JSON.parse(process.argv[1]).verification.appState))' "${context_summary}")"
  fi
  local current
  current="$(node "${SCRIPT_DIR}/../../hm-huawei-crash-mr-feishu/scripts/git_worktree_fingerprint.mjs" --repo "${worktree}")"
  if [[ "${current}" != "${expected}" ]]; then
    echo "ERROR: ${type} worktree differs from the state that passed verification" >&2
    exit 3
  fi
}

stage_safe_changes() {
  local worktree="$1"
  local files
  files="$({
    git -C "${worktree}" diff --name-only HEAD
    git -C "${worktree}" ls-files --others --exclude-standard
  } | awk 'NF && !seen[$0]++')"
  if [[ -z "${files}" ]]; then
    echo "ERROR: no changes found: ${worktree}" >&2
    exit 3
  fi
  while IFS= read -r file; do
    case "${file}" in
      .env|.env.*|*/.env|*/.env.*|*credentials*.json|*.pem|*.key|\
      local.properties|*/local.properties|oh-package-lock.json5|*/oh-package-lock.json5|\
      oh_modules/*|*/oh_modules/*|build/*|*/build/*|.hvigor/*|*/.hvigor/*|\
      *.hap|*.har)
        echo "ERROR: refusing to commit generated, local, or sensitive file: ${file}" >&2
        exit 4
        ;;
    esac
    git -C "${worktree}" add -- "${file}"
  done <<< "${files}"
  if [[ -z "$(git -C "${worktree}" diff --cached --name-only)" ]]; then
    echo "ERROR: no staged source changes: ${worktree}" >&2
    exit 3
  fi
}

create_delivery() {
  local type="$1"
  local description="$2"
  local worktree branch target
  worktree="$(repo_field "${type}" worktree)"
  branch="$(repo_field "${type}" branch)"
  target="$(repo_field "${type}" targetBranch)"

  local scope="app"
  [[ "${type}" == "har" ]] && scope="har"
  local commit_title="fix(${scope}): 修复 ${bug_id} 鸿蒙测试问题"
  local command_log resume_json resume_status commit
  command_log="$(mktemp)"
  resume_json="$(result_json_for_type "${type}")"
  resume_status="$(node -e 'process.stdout.write(String(JSON.parse(process.argv[1]).status || ""))' "${resume_json}")"
  commit="$(node -e 'process.stdout.write(String(JSON.parse(process.argv[1]).commit || ""))' "${resume_json}")"

  if [[ -z "${resume_status}" ]]; then
    validate_verified_state "${type}" "${worktree}"
    stage_safe_changes "${worktree}"
    if ! git -C "${worktree}" commit -m "${commit_title}" > "${command_log}" 2>&1; then
      notify_partial "${type} 提交失败，分支：${branch}。"
      cat "${command_log}" >&2
      rm -f "${command_log}"
      return 5
    fi
    commit="$(git -C "${worktree}" rev-parse HEAD)"
    record_result "${type}" "committed" "${branch}" "${commit}"
    resume_status="committed"
  elif [[ "${resume_status}" != "committed" && "${resume_status}" != "pushed" ]]; then
    echo "ERROR: unsupported ${type} partial delivery state: ${resume_status}" >&2
    rm -f "${command_log}"
    return 5
  fi

  if [[ "$(git -C "${worktree}" rev-parse HEAD)" != "${commit}" ]]; then
    echo "ERROR: ${type} worktree HEAD differs from recorded partial commit" >&2
    rm -f "${command_log}"
    return 5
  fi
  if [[ "${resume_status}" == "committed" ]]; then
    if ! git -C "${worktree}" push -u origin HEAD > "${command_log}" 2>&1; then
      notify_partial "${type} 分支推送失败，分支：${branch}。"
      cat "${command_log}" >&2
      rm -f "${command_log}"
      return 5
    fi
    record_result "${type}" "pushed" "${branch}" "${commit}"
  else
    remote_commit="$(git -C "${worktree}" ls-remote --heads origin "refs/heads/${branch}" | awk '{print $1}')"
    if [[ "${remote_commit}" != "${commit}" ]]; then
      echo "ERROR: ${type} remote branch differs from recorded partial commit" >&2
      rm -f "${command_log}"
      return 5
    fi
  fi

  local final_description mr_output
  final_description="$(mktemp)"
  mr_output="$(mktemp)"
  cp "${description}" "${final_description}"
  printf '\n\n%s\n' "$(node "${SCRIPT_DIR}/gitlab_bug_state.mjs" metadata \
    --project-key "${project_key}" --bug-id "${bug_id}" --target "${target}")" \
    >> "${final_description}"
  set +e
  (
    cd "${worktree}"
    "${SCRIPT_DIR}/../../hm-huawei-crash-mr-feishu/scripts/gitlab_create_mr.sh" \
      --source "${branch}" \
      --target "${target}" \
      --title "${commit_title}" \
      --description-file "${final_description}"
  ) > "${mr_output}" 2>&1
  local mr_status=$?
  set -e
  local mr_url
  mr_url="$(awk -F= '/^MR_URL=/{print substr($0, index($0, "=") + 1)}' "${mr_output}" | tail -n 1)"
  if [[ "${mr_status}" -ne 0 || -z "${mr_url}" ]]; then
    local project_path existing_state
    project_path="$(repo_field "${type}" projectPath)"
    set +e
    existing_state="$(node "${SCRIPT_DIR}/gitlab_bug_state.mjs" check \
      --project "${project_path}" \
      --bug-id "${bug_id}" \
      --target "${target}" \
      --repo "${worktree}" 2>/dev/null)"
    local check_status=$?
    set -e
    if [[ "${check_status}" -eq 0 ]]; then
      mr_url="$(node -e '
const state = JSON.parse(process.argv[1]);
if (
  state.status === "in_progress" &&
  state.sourceBranch === process.argv[2] &&
  state.targetBranch === process.argv[3] &&
  state.mrUrl
) process.stdout.write(state.mrUrl);
' "${existing_state}" "${branch}" "${target}")"
    fi
  fi
  if [[ "${mr_status}" -ne 0 && -z "${mr_url}" ]]; then
    notify_partial "${type} MR 创建失败，远端分支：${branch}。"
    cat "${mr_output}" >&2
    rm -f "${command_log}" "${final_description}" "${mr_output}"
    return 5
  fi
  if [[ -z "${mr_url}" ]]; then
    notify_partial "${type} MR 创建命令未返回可验证链接，远端分支：${branch}。"
    rm -f "${command_log}" "${final_description}" "${mr_output}"
    return 5
  fi
  record_result "${type}" "created" "${branch}" "${commit}" "${mr_url}"
  rm -f "${command_log}" "${final_description}" "${mr_output}"
}

if [[ "${has_har}" == "true" && -z "$(result_for_type har)" ]]; then
  create_delivery har "${HAR_DESCRIPTION}"
fi
if [[ -z "$(result_for_type app)" ]]; then
  create_delivery app "${APP_DESCRIPTION}"
fi

node - "${CONTEXT}" <<'NODE'
const fs = require('fs');
const file = process.argv[2];
const context = JSON.parse(fs.readFileSync(file, 'utf8'));
const expected = (context.repositories || []).filter((repo) => ['app', 'har'].includes(repo.type)).length;
const created = (context.delivery?.mrResults || []).filter((result) => result.status === 'created').length;
if (created !== expected) process.exit(3);
context.delivery.status = 'mrs_created';
context.delivery.mrsCreatedAt = new Date().toISOString();
fs.writeFileSync(file, `${JSON.stringify(context, null, 2)}\n`, { mode: 0o600 });
NODE

if ! node "${SCRIPT_DIR}/meegle_bug_workflow.mjs" transition \
  --context "${CONTEXT}" --to "已修复"; then
  notify_partial "MR 已创建，但 BUG 状态流转到“已修复”失败。"
  exit 6
fi

node - "${CONTEXT}" <<'NODE'
const fs = require('fs');
const file = process.argv[2];
const context = JSON.parse(fs.readFileSync(file, 'utf8'));
context.delivery.status = 'completed';
context.delivery.completedAt = new Date().toISOString();
fs.writeFileSync(file, `${JSON.stringify(context, null, 2)}\n`, { mode: 0o600 });
NODE

if ! node "${SCRIPT_DIR}/notify_iteration_bug.mjs" \
  --type completed --context "${CONTEXT}"; then
  cp "${CONTEXT}" "${partial_file}"
  echo "ERROR: MRs and status transition succeeded, but completion notification failed" >&2
  exit 7
fi

rm -f "${partial_file}"
node "${SCRIPT_DIR}/../../hm-huawei-crash-mr-feishu/scripts/cleanup_crash_worktrees.mjs" \
  --context "${CONTEXT}"
echo "DONE"
