#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/load_local_config.sh"
CONTEXT=""
MODE=""

usage() {
  cat <<'EOF'
Usage:
  verify_bug_fix.sh --context <file> --mode app|cross-repo
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --context) CONTEXT="${2:-}"; shift 2 ;;
    --mode) MODE="${2:-}"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "ERROR: unknown argument: $1" >&2; usage >&2; exit 2 ;;
  esac
done

if [[ ! -f "${CONTEXT}" || ( "${MODE}" != "app" && "${MODE}" != "cross-repo" ) ]]; then
  usage >&2
  exit 2
fi

notify_failure() {
  local reason="$1"
  node "${SCRIPT_DIR}/notify_iteration_bug.mjs" \
    --type interrupted \
    --context "${CONTEXT}" \
    --reason "${reason}"
}

if [[ "${MODE}" == "cross-repo" ]]; then
  node "${SCRIPT_DIR}/har_test_version.mjs" verify --context "${CONTEXT}"
  har_info="$(node -e '
const fs = require("fs");
const c = JSON.parse(fs.readFileSync(process.argv[1], "utf8"));
const har = (c.repositories || []).find((repo) => repo.type === "har");
if (!har) process.exit(2);
process.stdout.write(JSON.stringify(har));
' "${CONTEXT}")"
  har_worktree="$(node -e 'process.stdout.write(JSON.parse(process.argv[1]).worktree)' "${har_info}")"
  har_target="$(node -e 'process.stdout.write(JSON.parse(process.argv[1]).targetBranch)' "${har_info}")"
  har_changelog="$(node -e 'process.stdout.write(JSON.parse(process.argv[1]).changelogFile)' "${har_info}")"
  if ! git -C "${har_worktree}" diff --name-only "origin/${har_target}" |
    awk -v required="${har_changelog}" '$0 == required { found=1 } END { exit !found }'; then
    notify_failure "HAR 测试版本已更新，但 CHANGELOG 未按仓库现有格式更新。"
    echo "ERROR: HAR CHANGELOG must be modified: ${har_changelog}" >&2
    exit 3
  fi
  set +e
  AGC_SKIP_FAILURE_NOTIFICATION=true \
    "${SCRIPT_DIR}/../../hm-huawei-crash-mr-feishu/scripts/verify_har_integration.sh" \
    --context "${CONTEXT}"
  result=$?
  set -e
  if [[ "${result}" -ne 0 ]]; then
    notify_failure "HAR 与主工程联合构建验证失败，未创建 MR。"
    exit "${result}"
  fi
  echo "VERIFICATION=cross-repo-passed"
  exit 0
fi

app_worktree="$(node -e '
const fs = require("fs");
const c = JSON.parse(fs.readFileSync(process.argv[1], "utf8"));
const app = (c.repositories || []).find((repo) => repo.type === "app");
if (!app?.worktree) process.exit(2);
process.stdout.write(app.worktree);
' "${CONTEXT}")"
if [[ -z "$(git -C "${app_worktree}" status --porcelain=v1 --untracked-files=all)" ]]; then
  echo "ERROR: no app changes to verify" >&2
  exit 3
fi

if command -v ohpm >/dev/null 2>&1; then
  install_command="ohpm install --all"
elif [[ -x "/Applications/DevEco-Studio.app/Contents/tools/ohpm/bin/ohpm" ]]; then
  install_command="\"/Applications/DevEco-Studio.app/Contents/tools/ohpm/bin/ohpm\" install --all"
else
  notify_failure "找不到 ohpm，主工程依赖无法安装，未创建 MR。"
  echo "ERROR: ohpm not found" >&2
  exit 3
fi
if ! (cd "${app_worktree}" && bash -lc "${install_command}"); then
  notify_failure "主工程依赖安装失败，未创建 MR。"
  exit 3
fi

if [[ -n "${ITERATION_BUG_VERIFY_COMMAND:-}" ]]; then
  verify_command="${ITERATION_BUG_VERIFY_COMMAND}"
else
  hvigorw="/Applications/DevEco-Studio.app/Contents/tools/hvigor/bin/hvigorw"
  deveco_node_home="/Applications/DevEco-Studio.app/Contents/tools/node"
  deveco_sdk_home="/Applications/DevEco-Studio.app/Contents/sdk"
  if [[ ! -x "${hvigorw}" ]]; then
    echo "ERROR: DevEco hvigorw not found; configure ITERATION_BUG_VERIFY_COMMAND" >&2
    exit 3
  fi
  verify_command="NODE_HOME=\"${deveco_node_home}\" DEVECO_SDK_HOME=\"${deveco_sdk_home}\" \"${hvigorw}\" assembleHap -p product=default -p buildMode=debug --no-daemon"
fi

if ! (cd "${app_worktree}" && bash -lc "${verify_command}"); then
  notify_failure "主工程 Debug HAP 构建失败，未创建 MR。"
  exit 3
fi

app_state="$(node "${SCRIPT_DIR}/../../hm-huawei-crash-mr-feishu/scripts/git_worktree_fingerprint.mjs" \
  --repo "${app_worktree}")"
node - "${CONTEXT}" "${app_state}" <<'NODE'
const fs = require('fs');
const [file, stateText] = process.argv.slice(2);
const context = JSON.parse(fs.readFileSync(file, 'utf8'));
context.verification = {
  status: 'passed',
  mode: 'app',
  appState: JSON.parse(stateText),
  verifiedAt: new Date().toISOString(),
};
fs.writeFileSync(file, `${JSON.stringify(context, null, 2)}\n`, { mode: 0o600 });
NODE
echo "VERIFICATION=app-passed"
