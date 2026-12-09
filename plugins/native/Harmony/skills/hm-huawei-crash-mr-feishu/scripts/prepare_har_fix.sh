#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
AGC_SKILL_BLOCKED_STAGE="prepare_har_fix.sh"
source "${SCRIPT_DIR}/trap_skill_blocked.sh"
source "${SCRIPT_DIR}/load_local_config.sh"

CONTEXT_FILE="${AGC_CONTEXT_FILE:-/tmp/agc_crash_fix_context.json}"
REGISTRY_FILE="${AGC_HAR_REGISTRY:-${SCRIPT_DIR}/../har-repositories.json}"
REPO_KEY=""
MODULE_SCOPE=""
APP_MODULE_SCOPE=""

usage() {
  cat <<'EOF'
Usage:
  prepare_har_fix.sh --repo-key <key> --app-module-scope <relative-path> \
    [--module-scope <relative-path>] [--context <file>]

Only one HAR repository is supported per crash fix. If multiple HAR repositories
must change, send a chain-HAR notification instead of calling this script.
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --repo-key|--module-scope|--app-module-scope|--context)
      if [[ $# -lt 2 ]]; then
        echo "ERROR: missing value for $1" >&2
        exit 2
      fi
      ;;
  esac
  case "$1" in
    --repo-key)
      REPO_KEY="${2:-}"
      shift 2
      ;;
    --module-scope)
      MODULE_SCOPE="${2:-}"
      shift 2
      ;;
    --app-module-scope)
      APP_MODULE_SCOPE="${2:-}"
      shift 2
      ;;
    --context)
      CONTEXT_FILE="${2:-}"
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

if [[ -z "${REPO_KEY}" || -z "${APP_MODULE_SCOPE}" || ! -f "${CONTEXT_FILE}" ]]; then
  usage >&2
  exit 2
fi

repo_json="$(node "${SCRIPT_DIR}/har_registry.mjs" get \
  --file "${REGISTRY_FILE}" \
  --key "${REPO_KEY}")"

read_repo_field() {
  node -e '
const value = JSON.parse(process.argv[1])[process.argv[2]];
if (value === undefined || value === null) process.exit(1);
process.stdout.write(String(value));
' "${repo_json}" "$1"
}

git_url="$(read_repo_field gitUrl)"
project_path="$(read_repo_field projectPath)"
target_branch="$(read_repo_field targetBranch)"
configured_module_path="$(read_repo_field modulePath)"
package_file="$(read_repo_field packageFile)"
readme_file="$(read_repo_field readmeFile)"
changelog_file="$(read_repo_field changelogFile)"
build_command="$(read_repo_field buildCommand)"
artifact_path="$(read_repo_field artifactPath)"
local_repo_path="$(node -e 'process.stdout.write(JSON.parse(process.argv[1]).localRepoPath || "")' "${repo_json}")"
packages_json="$(node -e 'process.stdout.write(JSON.stringify(JSON.parse(process.argv[1]).packages || []))' "${repo_json}")"
package_name="$(node -e '
const packages = JSON.parse(process.argv[1]);
if (!packages[0]) process.exit(2);
process.stdout.write(packages[0]);
' "${packages_json}")"
[[ -n "${MODULE_SCOPE}" ]] || MODULE_SCOPE="${configured_module_path}"

issue_hash="$(node -e '
const fs = require("fs");
process.stdout.write(String(JSON.parse(fs.readFileSync(process.argv[1], "utf8")).issueHash || ""));
' "${CONTEXT_FILE}")"
if [[ -z "${issue_hash}" ]]; then
  echo "ERROR: issueHash is missing from context" >&2
  exit 2
fi
app_baselines="$(node -e '
const fs = require("fs");
const context = JSON.parse(fs.readFileSync(process.argv[1], "utf8"));
const app = (context.repositories || []).find((repo) => repo.type === "app");
if (!context.onlineSourceRoot || !app?.worktree) process.exit(2);
process.stdout.write(JSON.stringify({
  onlineSourceRoot: context.onlineSourceRoot,
  currentDevelopRoot: app.worktree
}));
' "${CONTEXT_FILE}")"
online_source_root="$(node -e 'process.stdout.write(JSON.parse(process.argv[1]).onlineSourceRoot)' "${app_baselines}")"
current_develop_root="$(node -e 'process.stdout.write(JSON.parse(process.argv[1]).currentDevelopRoot)' "${app_baselines}")"
online_dependency_json="$(node "${SCRIPT_DIR}/har_version.mjs" resolve-app-dependency \
  --root "${online_source_root}" \
  --package "${package_name}")"
current_dependency_json="$(node "${SCRIPT_DIR}/har_version.mjs" resolve-app-dependency \
  --root "${current_develop_root}" \
  --package "${package_name}")"
node -e '
const fs = require("fs");
const file = process.argv[1];
const context = JSON.parse(fs.readFileSync(file, "utf8"));
context.harDependencyBaseline = {
  packageName: process.argv[2],
  online: JSON.parse(process.argv[3]),
  currentDevelop: JSON.parse(process.argv[4]),
};
fs.writeFileSync(file, JSON.stringify(context, null, 2));
' "${CONTEXT_FILE}" "${package_name}" "${online_dependency_json}" "${current_dependency_json}"
if node -e '
const fs = require("fs");
const context = JSON.parse(fs.readFileSync(process.argv[1], "utf8"));
process.exit((context.repositories || []).some((repo) => repo.type === "har") ? 0 : 1);
' "${CONTEXT_FILE}"; then
  echo "ERROR: only one HAR repository can be modified per crash fix" >&2
  exit 3
fi

mr_check_file="$(mktemp)"
trap 'status=$?; rm -f "${mr_check_file}"; agc_skill_blocked_on_exit "${status}"' EXIT
check_open_mrs() {
  local check_project="$1"
  local check_target="$2"
  local check_scope="$3"
  local label="$4"
  set +e
  node "${SCRIPT_DIR}/gitlab_check_module_mrs.mjs" \
    --project "${check_project}" \
    --target "${check_target}" \
    --module-path "${check_scope}" > "${mr_check_file}"
  local check_status=$?
  set -e
  if [[ "${check_status}" -eq 3 ]]; then
    "${SCRIPT_DIR}/notify_crash_workflow.sh" \
      --type mr-blocked \
      --context "${CONTEXT_FILE}" \
      --reason "${label}存在修改同一模块的未合并 MR" \
      --solution "请先人工审核、合并或关闭冲突 MR，再重新执行本 Skill。" \
      --details-file "${mr_check_file}"
    echo "BLOCKED_BY_OPEN_MR=true"
    exit 3
  elif [[ "${check_status}" -ne 0 ]]; then
    echo "ERROR: failed to inspect open merge requests for ${label}" >&2
    exit "${check_status}"
  fi
}

app_mr_meta="$(node -e '
const fs = require("fs");
const context = JSON.parse(fs.readFileSync(process.argv[1], "utf8"));
const app = (context.repositories || []).find((repo) => repo.type === "app");
if (!app?.gitUrl || !app?.targetBranch) process.exit(2);
const ssh = /^git@[^:]+:(.+?)(?:\.git)?$/.exec(app.gitUrl);
const https = /^https?:\/\/[^/]+\/(.+?)(?:\.git)?$/.exec(app.gitUrl);
const project = ssh?.[1] || https?.[1];
if (!project) process.exit(2);
process.stdout.write(JSON.stringify({ project, targetBranch: app.targetBranch }));
' "${CONTEXT_FILE}")"
app_project="$(node -e 'process.stdout.write(JSON.parse(process.argv[1]).project)' "${app_mr_meta}")"
app_target="$(node -e 'process.stdout.write(JSON.parse(process.argv[1]).targetBranch)' "${app_mr_meta}")"

check_open_mrs "${project_path}" "${target_branch}" "${MODULE_SCOPE}" "HAR 仓库 ${REPO_KEY}"
check_open_mrs "${app_project}" "${app_target}" "${APP_MODULE_SCOPE}" "主工程模块 ${APP_MODULE_SCOPE}"

if [[ -n "${AGC_REPO_ROOT:-}" ]]; then
  main_repo_root="${AGC_REPO_ROOT}"
elif [[ -n "${YCMATH_HARMONY_ROOT:-}" ]]; then
  main_repo_root="${YCMATH_HARMONY_ROOT}"
else
  main_repo_root="$(git rev-parse --show-toplevel 2>/dev/null || true)"
fi
if [[ -z "${main_repo_root}" || ( ! -d "${main_repo_root}/.git" && ! -f "${main_repo_root}/.git" ) ]]; then
  echo "ERROR: cannot resolve YCMathHarmony repo root. Open the app workspace as cwd, or set AGC_REPO_ROOT / YCMATH_HARMONY_ROOT." >&2
  exit 2
fi
if [[ "${main_repo_root}" == */nativeskills ]]; then
  echo "ERROR: resolved repo root is nativeskills (${main_repo_root}). Run from YCMathHarmony workspace or set AGC_REPO_ROOT." >&2
  exit 2
fi
if [[ -n "${local_repo_path}" ]]; then
  repo_root="$(node -e 'const path = require("path"); process.stdout.write(path.resolve(process.argv[1], process.argv[2]));' \
    "${main_repo_root}" "${local_repo_path}")"
else
  repo_dir_name="$(node -e '
const value = process.argv[1].replace(/\/+$/, "");
const name = value.split(/[/:]/).pop().replace(/\.git$/, "");
if (!name || name === "." || name === "..") process.exit(2);
process.stdout.write(name);
' "${git_url}")"
  repo_root="$(dirname "${main_repo_root}")/${repo_dir_name}"
fi
worktree="${main_repo_root}/.cursor/worktrees/${issue_hash}-${REPO_KEY}"
branch="fix/huawei-crash/${REPO_KEY}-${issue_hash}"

if [[ ! -e "${repo_root}" ]]; then
  mkdir -p "$(dirname "${repo_root}")"
  git clone --branch "${target_branch}" --single-branch "${git_url}" "${repo_root}"
elif [[ ! -d "${repo_root}/.git" ]]; then
  echo "ERROR: HAR local path exists but is not a Git repository: ${repo_root}" >&2
  echo "BLOCK_REASON=HAR 本地路径存在，但不是 Git 仓库"
  echo "HAR_REPO_PATH=${repo_root}"
  exit 3
else
  actual_origin="$(git -C "${repo_root}" remote get-url origin)"
  if ! node -e '
const parseProject = (value) => {
  const ssh = /^[^@]+@[^:]+:(.+?)(?:\.git)?$/.exec(value);
  const https = /^https?:\/\/[^/]+\/(.+?)(?:\.git)?$/.exec(value);
  return (ssh?.[1] || https?.[1] || "").toLowerCase();
};
process.exit(parseProject(process.argv[1]) === process.argv[2].toLowerCase() ? 0 : 1);
' "${actual_origin}" "${project_path}"; then
    echo "ERROR: HAR repository origin mismatch for ${REPO_KEY}: ${actual_origin}" >&2
    echo "BLOCK_REASON=HAR 本地仓库的 origin 与配置的 GitLab 工程不一致"
    echo "HAR_REPO_PATH=${repo_root}"
    exit 3
  fi
fi

dirty_status="$(git -C "${repo_root}" status --porcelain=v1 --untracked-files=all)"
if [[ -n "${dirty_status}" ]]; then
  echo "ERROR: HAR repository has uncommitted changes: ${repo_root}" >&2
  echo "BLOCK_REASON=HAR 本地仓库存在未提交代码，为避免覆盖用户改动已停止修复"
  echo "HAR_REPO_PATH=${repo_root}"
  echo "UNCOMMITTED_FILES_BEGIN"
  printf '%s\n' "${dirty_status}"
  echo "UNCOMMITTED_FILES_END"
  exit 3
fi

git -C "${repo_root}" fetch --prune origin "${target_branch}"
if ! git -C "${repo_root}" show-ref --verify --quiet "refs/remotes/origin/${target_branch}"; then
  echo "ERROR: HAR remote target branch does not exist: origin/${target_branch}" >&2
  exit 3
fi

# shellcheck source=discard_unpushed_fix_checkout.sh
source "${SCRIPT_DIR}/discard_unpushed_fix_checkout.sh"
if git -C "${repo_root}" show-ref --verify --quiet "refs/remotes/origin/${branch}"; then
  "${SCRIPT_DIR}/feishu_webhook_post.sh" --text "$(printf '【鸿蒙线上崩溃处理暂停：存在上次交付状态】\nHAR：%s\n原因：远端已存在同一崩溃修复分支 %s\n建议方案：请人工检查已有分支或 MR，处理后再重新执行本 Skill。' "${REPO_KEY}" "${branch}")"
  echo "FEISHU_BLOCKED_NOTIFICATION=sent"
  echo "ERROR: HAR remote branch already exists: ${branch}" >&2
  exit 3
fi
discard_unpushed_fix_checkout "${repo_root}" "${worktree}" "${branch}"

git -C "${repo_root}" worktree add -b "${branch}" "${worktree}" "origin/${target_branch}"

node -e '
const fs = require("fs");
const contextFile = process.argv[1];
const context = JSON.parse(fs.readFileSync(contextFile, "utf8"));
if ((context.repositories || []).some((repo) => repo.type === "har")) {
  console.error("ERROR: only one HAR repository can be modified per crash fix");
  process.exit(3);
}
const har = {
  key: process.argv[2],
  type: "har",
  gitUrl: process.argv[3],
  projectPath: process.argv[4],
  repoRoot: process.argv[5],
  worktree: process.argv[6],
  branch: process.argv[7],
  targetBranch: process.argv[8],
  modulePath: process.argv[9],
  packageFile: process.argv[10],
  readmeFile: process.argv[11],
  changelogFile: process.argv[12],
  buildCommand: process.argv[13],
  artifactPath: process.argv[14],
  packages: JSON.parse(process.argv[15]),
  status: "prepared"
};
context.mode = "cross_repo";
context.moduleScope = har.modulePath;
context.appModuleScope = process.argv[16];
context.repositories = [har, ...(context.repositories || [])];
const app = context.repositories.find((repo) => repo.type === "app");
if (app) app.modulePath = context.appModuleScope;
context.buildOrder = [har.key, "main-app"];
context.mrResults = [];
fs.writeFileSync(contextFile, JSON.stringify(context, null, 2));
' "${CONTEXT_FILE}" "${REPO_KEY}" "${git_url}" "${project_path}" "${repo_root}" \
  "${worktree}" "${branch}" "${target_branch}" "${MODULE_SCOPE}" "${package_file}" \
  "${readme_file}" "${changelog_file}" "${build_command}" "${artifact_path}" \
  "${packages_json}" "${APP_MODULE_SCOPE}"

echo "MODE=cross_repo"
echo "HAR_REPO_KEY=${REPO_KEY}"
echo "ONLINE_HAR_VERSION=$(node -e 'process.stdout.write(JSON.parse(process.argv[1]).version)' "${online_dependency_json}")"
echo "CURRENT_DEVELOP_HAR_VERSION=$(node -e 'process.stdout.write(JSON.parse(process.argv[1]).version)' "${current_dependency_json}")"
echo "HAR_WORKTREE_PATH=${worktree}"
echo "HAR_SOURCE_BRANCH=${branch}"
echo "HAR_TARGET_BRANCH=${target_branch}"
echo "CONTEXT_FILE=${CONTEXT_FILE}"
