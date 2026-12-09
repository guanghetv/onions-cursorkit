#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"

usage() {
  cat <<'EOF'
Usage:
  deliver_perf_scan.sh --context <json> --key <repo-key> \
    [--findings <json>] [--fixed-notes <text>] [--manual-notes <text>]
EOF
}

context=""
key=""
findings=""
fixed_notes=""
manual_notes=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    -h|--help) usage; exit 0 ;;
    --context) context="${2-}"; shift 2 ;;
    --key) key="${2-}"; shift 2 ;;
    --findings) findings="${2-}"; shift 2 ;;
    --fixed-notes) fixed_notes="${2-}"; shift 2 ;;
    --manual-notes) manual_notes="${2-}"; shift 2 ;;
    *) echo "Unknown arg: $1" >&2; usage >&2; exit 2 ;;
  esac
done

if [[ -z "${context}" || -z "${key}" || ! -f "${context}" ]]; then
  usage >&2
  exit 2
fi

eval "$(python3 - "${context}" "${key}" <<'PY'
import json, sys, shlex
data = json.load(open(sys.argv[1], encoding="utf-8"))
key = sys.argv[2]
item = next((r for r in data.get("repos", []) if r.get("key") == key), None)
if not item:
    print("echo 'ERROR: repo key not in context' >&2; exit 2")
    raise SystemExit(0)
def emit(name, value):
    print(f"{name}={shlex.quote(str(value or ''))}")
emit("REPO_KIND", item.get("kind"))
emit("PROJECT_PATH", item.get("projectPath"))
emit("TARGET_BRANCH", item.get("targetBranch"))
emit("REPO_PATH", item.get("repo"))
emit("WORKTREE", item.get("worktree"))
emit("BASELINE_SHA", item.get("baselineSha"))
emit("REPO_STATUS", item.get("status"))
PY
)"

if [[ "${REPO_STATUS}" != "ready" ]]; then
  echo "ERROR: repo ${key} is not ready (${REPO_STATUS})" >&2
  exit 1
fi
if [[ ! -d "${WORKTREE}" ]]; then
  echo "ERROR: worktree missing: ${WORKTREE}" >&2
  exit 1
fi

cd "${WORKTREE}"

list_out="$("${SCRIPT_DIR}/gitlab_list_open_perf_mr.sh" --repo "${WORKTREE}")"
echo "${list_out}"
if echo "${list_out}" | grep -q '^SKIP_OPEN_MR=true$'; then
  echo "SKIP_REASON=open_perf_scan_mr"
  exit 0
fi

version_notes=""
if [[ "${REPO_KIND}" == "app" ]]; then
  node "${SCRIPT_DIR}/bump_formal_versions.mjs" apply-app \
    --worktree "${WORKTREE}" \
    --context "${context}"
fi

if git diff --quiet && git diff --cached --quiet; then
  echo "NO_CODE_CHANGES=true"
  exit 0
fi

if [[ "${REPO_KIND}" == "sdk" ]]; then
  bump_out="$(node "${SCRIPT_DIR}/bump_formal_versions.mjs" bump \
    --worktree "${WORKTREE}" \
    --context "${context}" \
    --key "${key}")"
  echo "${bump_out}"
  version_notes="$(printf '%s\n' "${bump_out}" | python3 -c '
import json,sys
raw=sys.stdin.read()
start=raw.find("{")
end=raw.rfind("}")
if start<0 or end<start:
    raise SystemExit(0)
data=json.loads(raw[start:end+1])
for note in data.get("notes") or []:
    print(f"- {note}")
')"
fi

DATE_TAG="$(date +%Y%m%d)"
safe_key="$(printf '%s' "${key}" | tr '[:upper:]' '[:lower:]' | tr -c 'a-z0-9-' '-')"
branch="perf-scan/${DATE_TAG}-${safe_key}"

git checkout -B "${branch}"
git add -u
if git diff --cached --quiet; then
  echo "NO_CODE_CHANGES=true"
  exit 0
fi

scope="${key}"
git commit -m "$(cat <<EOF
fix(${scope}): 修复扫描发现的性能/泄漏问题

基线 ${TARGET_BRANCH} ${BASELINE_SHA}
EOF
)"

git push -u origin "HEAD:${branch}"

desc_file="$(mktemp)"
trap 'rm -f "${desc_file}"' EXIT
{
  echo "## 扫描基线"
  echo
  echo "- 仓库: ${PROJECT_PATH}"
  echo "- 目标分支: ${TARGET_BRANCH}"
  echo "- SHA: \`${BASELINE_SHA}\`"
  echo
  echo "## 已修条目"
  echo
  if [[ -n "${fixed_notes}" ]]; then
    printf '%s\n' "${fixed_notes}"
  else
    echo "- 见提交 diff"
  fi
  if [[ -n "${version_notes}" ]]; then
    echo
    echo "## 版本号"
    echo
    echo "正式版：第二位 +1，第三位归 0。同仓 \`@yangcong/\` module 对齐到同一版本，并同步 oh-package、仓内依赖、CHANGELOG 与 README 当前版本声明。"
    echo
    printf '%s\n' "${version_notes}"
  fi
  echo
  echo "## 未修 / 待人工"
  echo
  if [[ -n "${manual_notes}" ]]; then
    printf '%s\n' "${manual_notes}"
  else
    echo "- 无"
  fi
  if [[ -n "${findings}" && -f "${findings}" ]]; then
    echo
    echo "## 启发式线索摘要"
    echo
    python3 - "${findings}" <<'PY'
import json, sys
data = json.load(open(sys.argv[1], encoding="utf-8"))
issues = data.get("issues") or []
print(f"共 {len(issues)} 条线索（含未自动修复项）。")
for issue in issues[:40]:
    print(f"- `{issue.get('file')}:{issue.get('line')}` {issue.get('category')} / {issue.get('confidence')}: {issue.get('message')}")
if len(issues) > 40:
    print(f"- ... 其余 {len(issues) - 40} 条省略")
PY
  fi
  echo
  echo "## 风险"
  echo
  echo "- 静态修复，未跑 DevEco 全量构建"
} > "${desc_file}"

title="fix(perf-scan): ${key} 高置信性能与泄漏修复"
"${SCRIPT_DIR}/gitlab_create_mr.sh" \
  --repo "${WORKTREE}" \
  --source "${branch}" \
  --target "${TARGET_BRANCH}" \
  --title "${title}" \
  --description-file "${desc_file}"
