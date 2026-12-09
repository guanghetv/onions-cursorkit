#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REGISTRY="${ITERATION_BUG_HAR_REGISTRY:-${SCRIPT_DIR}/../../hm-huawei-crash-mr-feishu/har-repositories.json}"
CONTEXT=""
REPO=""
TYPE=""
TARGET=""
REPO_KEY=""

usage() {
  cat <<'EOF'
Usage:
  prepare_bug_worktree.sh --context <file> --repo <root> --type app|har \
    --target <related-branch> [--repo-key <registry-key>]
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --context) CONTEXT="${2:-}"; shift 2 ;;
    --repo) REPO="${2:-}"; shift 2 ;;
    --type) TYPE="${2:-}"; shift 2 ;;
    --target) TARGET="${2:-}"; shift 2 ;;
    --repo-key) REPO_KEY="${2:-}"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "ERROR: unknown argument: $1" >&2; usage >&2; exit 2 ;;
  esac
done

if [[ ! -f "${CONTEXT}" || ! -d "${REPO}" || -z "${TARGET}" ]]; then
  usage >&2
  exit 2
fi
if [[ "${TYPE}" != "app" && "${TYPE}" != "har" ]]; then
  echo "ERROR: --type must be app or har" >&2
  exit 2
fi
if [[ "${TYPE}" == "har" && -z "${REPO_KEY}" ]]; then
  echo "ERROR: HAR worktree requires --repo-key" >&2
  exit 2
fi
if ! git check-ref-format --branch "${TARGET}" >/dev/null 2>&1; then
  echo "ERROR: invalid related target branch: ${TARGET}" >&2
  exit 2
fi

REPO="$(cd "${REPO}" && pwd)"
if [[ "${TYPE}" == "har" && -n "$(git -C "${REPO}" status --porcelain=v1 --untracked-files=all)" ]]; then
  echo "ERROR: HAR repository has uncommitted files; refusing to modify: ${REPO}" >&2
  git -C "${REPO}" status --short >&2
  exit 3
fi

issue_json="$(node -e '
const fs = require("fs");
const c = JSON.parse(fs.readFileSync(process.argv[1], "utf8"));
if (!c.selected?.id) process.exit(2);
process.stdout.write(JSON.stringify(c.selected));
' "${CONTEXT}")"
issue_id="$(node -e 'process.stdout.write(String(JSON.parse(process.argv[1]).id))' "${issue_json}")"
issue_title="$(node -e 'process.stdout.write(String(JSON.parse(process.argv[1]).title || "bug"))' "${issue_json}")"
iteration="$(node -e 'process.stdout.write(String(JSON.parse(process.argv[1]).iteration || "iteration"))' "${issue_json}")"

slug="$(printf '%s' "${issue_title}" |
  tr '[:upper:]' '[:lower:]' |
  perl -CSDA -pe 's/【h】//ig; s/[^a-z0-9]+/-/g; s/^-+|-+$//g' |
  cut -c1-28)"
[[ -n "${slug}" ]] || slug="bug"
iteration_slug="$(printf '%s' "${iteration}" | perl -CSDA -pe 's/[^A-Za-z0-9._-]+/-/g; s/^-+|-+$//g' | cut -c1-24)"
[[ -n "${iteration_slug}" ]] || iteration_slug="iteration"
branch="fix/${iteration_slug}/${issue_id}-${slug}"
if ! git check-ref-format --branch "${branch}" >/dev/null 2>&1; then
  echo "ERROR: generated fix branch is invalid: ${branch}" >&2
  exit 2
fi

git -C "${REPO}" fetch origin "${TARGET}"
if ! git -C "${REPO}" show-ref --verify --quiet "refs/remotes/origin/${TARGET}"; then
  echo "ERROR: related target branch does not exist: origin/${TARGET}" >&2
  exit 3
fi
if git -C "${REPO}" ls-remote --exit-code --heads origin "refs/heads/${branch}" >/dev/null 2>&1; then
  echo "ERROR: remote fix branch already exists: ${branch}" >&2
  exit 4
fi
if git -C "${REPO}" show-ref --verify --quiet "refs/heads/${branch}"; then
  echo "ERROR: local fix branch already exists: ${branch}" >&2
  exit 4
fi

repo_hash="$(printf '%s' "${REPO}" | shasum -a 256 | cut -c1-10)"
worktree_root="${ITERATION_BUG_WORKTREE_ROOT:-${REPO}/.cursor/worktrees/iteration-bug}"
if [[ "${TYPE}" == "har" ]]; then
  worktree_root="${ITERATION_BUG_WORKTREE_ROOT:-$(dirname "${REPO}")/YCMathHarmony/.cursor/worktrees/iteration-bug}"
fi
worktree="${worktree_root}/${issue_id}-${repo_hash}/${TYPE}"
if [[ -e "${worktree}" ]]; then
  echo "ERROR: worktree path already exists: ${worktree}" >&2
  exit 4
fi
mkdir -p "$(dirname "${worktree}")"
git -C "${REPO}" worktree add -b "${branch}" "${worktree}" "origin/${TARGET}"

if [[ "${TYPE}" == "app" ]]; then
  if [[ -f "${REPO}/local.properties" ]]; then
    cp "${REPO}/local.properties" "${worktree}/local.properties"
  elif [[ -d "${HOME}/Library/Huawei/Sdk" ]]; then
    printf 'sdk.dir=%s\n' "${HOME}/Library/Huawei/Sdk" > "${worktree}/local.properties"
  fi
fi

origin="$(git -C "${REPO}" remote get-url origin)"
project_path="$(node -e '
const value = process.argv[1];
const ssh = /^git@[^:]+:(.+?)(?:\.git)?$/.exec(value);
const http = /^https?:\/\/[^/]+\/(.+?)(?:\.git)?$/.exec(value);
const project = ssh?.[1] || http?.[1];
if (!project) process.exit(2);
process.stdout.write(project);
' "${origin}")"

registry_json='{}'
if [[ "${TYPE}" == "har" ]]; then
  registry_json="$(node "${SCRIPT_DIR}/../../hm-huawei-crash-mr-feishu/scripts/har_registry.mjs" get \
    --file "${REGISTRY}" --key "${REPO_KEY}")"
fi

node - "${CONTEXT}" "${TYPE}" "${REPO_KEY}" "${REPO}" "${worktree}" "${branch}" \
  "${TARGET}" "${project_path}" "${registry_json}" <<'NODE'
const fs = require('fs');
const [contextFile, type, key, repoRoot, worktree, branch, targetBranch, projectPath, registryText] =
  process.argv.slice(2);
const context = JSON.parse(fs.readFileSync(contextFile, 'utf8'));
context.repositories ||= [];
if (context.repositories.some((repo) => repo.type === type)) {
  throw new Error(`context already has repository type: ${type}`);
}
const registry = JSON.parse(registryText);
context.repositories.push({
  ...registry,
  type,
  key: type === 'app' ? 'main-app' : key,
  repoRoot,
  worktree,
  branch,
  targetBranch,
  projectPath,
});
fs.writeFileSync(contextFile, `${JSON.stringify(context, null, 2)}\n`, { mode: 0o600 });
NODE

echo "WORKTREE_PATH=${worktree}"
echo "BRANCH=${branch}"
echo "TARGET_BRANCH=${TARGET}"
