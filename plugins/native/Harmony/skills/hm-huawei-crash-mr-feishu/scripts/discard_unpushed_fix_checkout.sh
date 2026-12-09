#!/usr/bin/env bash
# Remove one skill-owned worktree and its local branch.
# Caller must already confirm the branch was not pushed.

discard_unpushed_fix_checkout() {
  local repo="$1"
  local worktree="$2"
  local branch="${3:-}"
  if [[ -z "${repo}" || -z "${worktree}" ]]; then
    echo "ERROR: discard_unpushed_fix_checkout requires repo and worktree" >&2
    return 2
  fi
  if [[ -e "${worktree}" ]]; then
    local resolved_repo resolved_worktree
    resolved_repo="$(cd "${repo}" && pwd -P)"
    resolved_worktree="$(cd "${worktree}" && pwd -P)"
    if [[ "${resolved_worktree}" == "${resolved_repo}" ]]; then
      echo "ERROR: refusing to remove repository root: ${worktree}" >&2
      return 2
    fi
    git -C "${repo}" worktree remove --force "${worktree}"
  fi
  git -C "${repo}" worktree prune
  if [[ -n "${branch}" ]] && git -C "${repo}" show-ref --verify --quiet "refs/heads/${branch}"; then
    git -C "${repo}" branch -D "${branch}"
  fi
}
