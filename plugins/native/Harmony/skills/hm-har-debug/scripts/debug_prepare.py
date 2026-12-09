"""根据最新 commit 定位分支，改写模块版本文件（可 dry-run）。

GitLab branches?sort=updated_desc 的第一项 = 最新 commit 所在分支。
若是 master/main，工作分支改为 feat/har-debug，避免调试号进主干。
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from gitlab_client import GitLabClient, GitLabError
from version_bump import (
    VersionError,
    bump_debug_patch,
    collect_module_actions,
    current_version_from_modules,
    extract_oh_name,
    parse_build_modules,
    working_branch_for,
)

PROTECTED_BRANCHES = {"master", "main"}  # 文档/判断用；真正分流在 working_branch_for
AUTO_BRANCH = "feat/har-debug"


def pick_latest_branch(branches: List[Dict[str, Any]]) -> Dict[str, Any]:
    """调用方须已按 updated_desc 排序。"""
    if not branches:
        raise VersionError("仓库没有任何分支")
    return branches[0]


def load_module_files(
    client: GitLabClient,
    gitlab_path: str,
    ref: str,
    modules: List[str],
) -> Dict[str, str]:
    """拉取模块版本相关文件。oh-package.json5 缺失则无法升版。"""
    files: Dict[str, str] = {}
    for module in modules:
        for rel in (
            "{0}/oh-package.json5".format(module),
            "{0}/README.md".format(module),
            "{0}/CHANGELOG.md".format(module),
        ):
            try:
                files[rel] = client.get_file(gitlab_path, rel, ref)
            except GitLabError as exc:
                if exc.status_code == 404 and rel.endswith("oh-package.json5"):
                    raise VersionError("缺少 {0}（ref={1}）".format(rel, ref)) from exc
                if exc.status_code == 404:
                    continue
                raise
    try:
        files["README.md"] = client.get_file(gitlab_path, "README.md", ref)
    except GitLabError as exc:
        if exc.status_code != 404:
            raise
    return files


def plan_version_bump(
    client: GitLabClient,
    gitlab_path: str,
    *,
    changelog_note: str = "调试包自动升版",
) -> Dict[str, Any]:
    """算出工作分支、旧/新版本、commit actions。不写远程。"""
    branches = client.list_branches(gitlab_path)
    latest = pick_latest_branch(branches)
    latest_name = str(latest.get("name") or "")
    commit = latest.get("commit") or {}
    sha = str(commit.get("id") or "")
    short_id = str(commit.get("short_id") or sha[:8])
    if not latest_name or not sha:
        raise VersionError("无法解析最新分支或 commit")
    work_branch = working_branch_for(latest_name, AUTO_BRANCH)
    build_config = client.get_file(gitlab_path, "build.config", sha)
    modules = parse_build_modules(build_config)
    if not modules:
        raise VersionError("build.config 没有 BUILD_MODULE")
    files = load_module_files(client, gitlab_path, sha, modules)
    old_version = current_version_from_modules(files, modules)
    new_version = bump_debug_patch(old_version)
    sibling_names = []
    for module in modules:
        sibling_names.append(extract_oh_name(files["{0}/oh-package.json5".format(module)]))
    sibling_names = [name for name in sibling_names if name]
    actions = collect_module_actions(
        modules=modules,
        files=files,
        new_version=new_version,
        sibling_names=sibling_names,
        changelog_note=changelog_note,
    )
    recreate = work_branch != latest_name
    return {
        "latest_branch": latest_name,
        "commit": sha,
        "short_id": short_id,
        "work_branch": work_branch,
        "recreate_work_branch": recreate,
        "modules": modules,
        "old_version": old_version,
        "new_version": new_version,
        "files": [item["file_path"] for item in actions],
        "actions": actions,
        "message": "chore: bump debug HAR {0} -> {1}".format(old_version, new_version),
    }


def apply_version_bump(client: GitLabClient, gitlab_path: str, plan: Dict[str, Any]) -> Dict[str, Any]:
    """--execute：必要时重建 feat/har-debug，再提交升版。"""
    work_branch = plan["work_branch"]
    sha = plan["commit"]
    if plan.get("recreate_work_branch"):
        # 最新 commit 在 master：删掉过期的 feat/har-debug，从当前 SHA 重建
        try:
            existing = client.get_branch(gitlab_path, work_branch)
            existing_sha = str((existing.get("commit") or {}).get("id") or "")
            if existing_sha and existing_sha != sha:
                client.delete_branch(gitlab_path, work_branch)
                client.create_branch(gitlab_path, work_branch, sha)
            elif not existing_sha:
                client.create_branch(gitlab_path, work_branch, sha)
        except GitLabError as exc:
            if exc.status_code == 404:
                client.create_branch(gitlab_path, work_branch, sha)
            else:
                raise
    result = client.commit_actions(
        gitlab_path,
        work_branch,
        plan["message"],
        plan["actions"],
    )
    plan["commit_id"] = result.get("id") or result.get("short_id")
    return plan
