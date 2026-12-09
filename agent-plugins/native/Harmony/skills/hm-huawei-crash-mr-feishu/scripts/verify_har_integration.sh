#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
AGC_SKILL_BLOCKED_STAGE="verify_har_integration.sh"
source "${SCRIPT_DIR}/trap_skill_blocked.sh"
CONTEXT_FILE="${AGC_CONTEXT_FILE:-/tmp/agc_crash_fix_context.json}"

usage() {
  cat <<'EOF'
Usage:
  verify_har_integration.sh [--context <file>]

Builds one HAR, temporarily injects its artifact into the isolated app worktree,
clears ignored dependency caches, verifies the resolved local artifact, and
builds the Debug HAP. Temporary dependency declarations are always restored.
EOF
}

while [[ $# -gt 0 ]]; do
  if [[ "$1" == "--context" && $# -lt 2 ]]; then
    echo "ERROR: missing value for --context" >&2
    exit 2
  fi
  case "$1" in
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

if [[ ! -f "${CONTEXT_FILE}" ]]; then
  echo "ERROR: context file not found: ${CONTEXT_FILE}" >&2
  exit 2
fi

context_values="$(node -e '
const fs = require("fs");
const context = JSON.parse(fs.readFileSync(process.argv[1], "utf8"));
const harRepos = (context.repositories || []).filter((repo) => repo.type === "har");
const app = (context.repositories || []).find((repo) => repo.type === "app");
if (harRepos.length !== 1 || !app) {
  console.error("ERROR: integration verification requires exactly one HAR and one app repository");
  process.exit(2);
}
const har = harRepos[0];
const values = {
  harWorktree: har.worktree,
  buildCommand: har.buildCommand,
  artifactPath: har.artifactPath,
  packageName: har.selectedPackage || har.packages?.[0] || "",
  appWorktree: app.worktree
};
process.stdout.write(JSON.stringify(values));
' "${CONTEXT_FILE}")"

read_value() {
  node -e '
const value = JSON.parse(process.argv[1])[process.argv[2]];
if (value === undefined || value === null) process.exit(1);
process.stdout.write(typeof value === "string" ? value : JSON.stringify(value));
' "${context_values}" "$1"
}

har_worktree="$(read_value harWorktree)"
har_build_command="$(read_value buildCommand)"
artifact_path="${har_worktree}/$(read_value artifactPath)"
package_name="$(read_value packageName)"
app_dependency_files_json='[]'
app_worktree="$(read_value appWorktree)"

if [[ -z "${package_name}" || ! -d "${har_worktree}" || ! -d "${app_worktree}" ]]; then
  echo "ERROR: invalid HAR integration context" >&2
  exit 2
fi

log_file="$(mktemp)"
backup_dir="$(mktemp -d)"
restored=false

restore_dependency_files() {
  if [[ "${restored}" == "true" ]]; then
    return
  fi
  if [[ -f "${backup_dir}/manifest.json" ]]; then
    node -e '
const fs = require("fs");
const path = require("path");
const backupDir = process.argv[1];
const records = JSON.parse(fs.readFileSync(path.join(backupDir, "manifest.json"), "utf8"));
for (const record of records) {
  fs.copyFileSync(path.join(backupDir, record.backup), record.file);
}
' "${backup_dir}"
    node -e '
const fs = require("fs");
const path = require("path");
const root = process.argv[1];
const files = JSON.parse(process.argv[2]);
const dirs = new Set([root, ...files.map((file) => path.dirname(path.join(root, file)))]);
for (const dir of dirs) {
  fs.rmSync(path.join(dir, "oh_modules"), { recursive: true, force: true });
  fs.rmSync(path.join(dir, "oh-package-lock.json5"), { force: true });
}
' "${app_worktree}" "${app_dependency_files_json}"
  fi
  restored=true
}

cleanup() {
  restore_dependency_files
  rm -rf "${backup_dir}"
  rm -f "${log_file}"
}
trap 'status=$?; cleanup; agc_skill_blocked_on_exit "${status}"' EXIT

if ! (cd "${har_worktree}" && bash -lc "${har_build_command}") > "${log_file}" 2>&1; then
  echo "ERROR: HAR 构建失败，详细错误仅保留在本地终端。" >&2
  tail -n 20 "${log_file}" >&2
  exit 3
fi
if [[ ! -f "${artifact_path}" ]]; then
  echo "ERROR: HAR 构建命令成功，但未找到产物：${artifact_path}" >&2
  exit 3
fi

artifact_checksum_before="$(shasum -a 256 "${artifact_path}" | awk '{print $1}')"

app_dependency_files_json="$(node "${SCRIPT_DIR}/har_version.mjs" find-app-dependencies \
  --root "${app_worktree}" \
  --package "${package_name}" | node -e '
let input = "";
process.stdin.on("data", (chunk) => input += chunk);
process.stdin.on("end", () => {
  const files = [...new Set(JSON.parse(input).map((item) => item.file))];
  process.stdout.write(JSON.stringify(files));
});
')"
if [[ "${app_dependency_files_json}" == "[]" ]]; then
  echo "ERROR: 主工程中未找到 ${package_name} 的有效依赖声明" >&2
  exit 3
fi

node -e '
const fs = require("fs");
const path = require("path");
const appRoot = process.argv[1];
const packageName = process.argv[2];
const files = JSON.parse(process.argv[3]);
const backupDir = process.argv[4];
if (!files.length) {
  console.error(`ERROR: no app dependency declaration found for ${packageName}`);
  process.exit(2);
}
const records = [];
for (let index = 0; index < files.length; index++) {
  const file = path.join(appRoot, files[index]);
  const backup = `${index}.json5`;
  fs.copyFileSync(file, path.join(backupDir, backup));
  records.push({ file, backup });
}
fs.writeFileSync(path.join(backupDir, "manifest.json"), JSON.stringify(records));
' "${app_worktree}" "${package_name}" "${app_dependency_files_json}" "${backup_dir}"

while IFS= read -r dependency_file; do
  node "${SCRIPT_DIR}/har_version.mjs" replace-dependency \
    --file "${app_worktree}/${dependency_file}" \
    --package "${package_name}" \
    --value "file:${artifact_path}" >/dev/null
done < <(node -e '
for (const file of JSON.parse(process.argv[1])) console.log(file);
' "${app_dependency_files_json}")

node -e '
const fs = require("fs");
const path = require("path");
const root = process.argv[1];
const files = JSON.parse(process.argv[2]);
const dirs = new Set([root, ...files.map((file) => path.dirname(path.join(root, file)))]);
for (const dir of dirs) {
  fs.rmSync(path.join(dir, "oh_modules"), { recursive: true, force: true });
  fs.rmSync(path.join(dir, "oh-package-lock.json5"), { force: true });
}
' "${app_worktree}" "${app_dependency_files_json}"

if [[ -n "${AGC_APP_INSTALL_COMMAND:-}" ]]; then
  install_command="${AGC_APP_INSTALL_COMMAND}"
elif command -v ohpm >/dev/null 2>&1; then
  install_command="ohpm install --all"
elif [[ -x "/Applications/DevEco-Studio.app/Contents/tools/ohpm/bin/ohpm" ]]; then
  install_command="\"/Applications/DevEco-Studio.app/Contents/tools/ohpm/bin/ohpm\" install --all"
else
  echo "ERROR: 找不到 ohpm；请配置 AGC_APP_INSTALL_COMMAND" >&2
  exit 3
fi

if ! (cd "${app_worktree}" && bash -lc "${install_command}") > "${log_file}" 2>&1; then
  echo "ERROR: 主工程依赖安装失败，详细错误仅保留在本地终端。" >&2
  tail -n 20 "${log_file}" >&2
  exit 3
fi

if ! rg --no-ignore -F "${artifact_path}" "${app_worktree}" --glob '**/oh-package-lock.json5' >/dev/null 2>&1; then
  echo "ERROR: 依赖锁文件未解析到本地 HAR 产物：${artifact_path}" >&2
  exit 3
fi

if [[ -n "${AGC_VERIFY_COMMAND:-}" ]]; then
  app_build_command="${AGC_VERIFY_COMMAND}"
else
  hvigorw="/Applications/DevEco-Studio.app/Contents/tools/hvigor/bin/hvigorw"
  deveco_node_home="/Applications/DevEco-Studio.app/Contents/tools/node"
  deveco_sdk_home="/Applications/DevEco-Studio.app/Contents/sdk"
  app_build_command="NODE_HOME=\"${deveco_node_home}\" DEVECO_SDK_HOME=\"${deveco_sdk_home}\" \"${hvigorw}\" assembleHap -p product=default -p buildMode=debug --no-daemon"
fi
if ! (cd "${app_worktree}" && bash -lc "${app_build_command}") > "${log_file}" 2>&1; then
  echo "ERROR: 主工程联合构建失败，详细错误仅保留在本地终端。" >&2
  tail -n 20 "${log_file}" >&2
  exit 3
fi

artifact_checksum_after="$(shasum -a 256 "${artifact_path}" | awk '{print $1}')"
if [[ "${artifact_checksum_before}" != "${artifact_checksum_after}" ]]; then
  echo "ERROR: 联合构建期间 HAR 产物发生变化，checksum 不一致" >&2
  exit 3
fi

restore_dependency_files
har_fingerprint="$(node "${SCRIPT_DIR}/git_worktree_fingerprint.mjs" --repo "${har_worktree}")"
app_fingerprint="$(node "${SCRIPT_DIR}/git_worktree_fingerprint.mjs" --repo "${app_worktree}")"
node -e '
const fs = require("fs");
const file = process.argv[1];
const context = JSON.parse(fs.readFileSync(file, "utf8"));
context.verification = {
  status: "passed",
  harArtifact: process.argv[2],
  harSha256: process.argv[3],
  harState: JSON.parse(process.argv[4]),
  appState: JSON.parse(process.argv[5]),
  resolvedAppDependencyFiles: JSON.parse(process.argv[6]),
  verifiedAt: new Date().toISOString()
};
fs.writeFileSync(file, JSON.stringify(context, null, 2));
' "${CONTEXT_FILE}" "${artifact_path}" "${artifact_checksum_after}" \
  "${har_fingerprint}" "${app_fingerprint}" "${app_dependency_files_json}"
echo "HAR_ARTIFACT=${artifact_path}"
echo "HAR_SHA256=${artifact_checksum_after}"
echo "HAR_BUILD=passed"
echo "APP_INTEGRATION_BUILD=passed"
