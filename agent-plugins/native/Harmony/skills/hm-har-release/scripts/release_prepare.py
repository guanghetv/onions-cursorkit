"""指定 Tag 不存在时：在 master/main 对齐版本并创建 Tag。

已存在的 Tag 一律复用，不改文件、不 force 重建。
创建前若主干 oh-package 还不是目标 x.y.0，先在主干 commit 再打 Tag，
这样 Jenkins MASTER_CHECK=是 才能通过（Tag 包含最新 master）。
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from gitlab_client import GitLabClient, GitLabError
from library_onboard import infer_build_modules
from version_bump import (
    VersionError,
    collect_module_actions,
    current_version_from_modules,
    default_build_config,
    extract_oh_name,
    filter_changed_actions,
    parse_build_modules,
)


def resolve_base_branch(client: GitLabClient, gitlab_path: str) -> Dict[str, Any]:
    """优先 master，没有再试 main。都没有则无法按「基于主干」建 Tag。"""
    last_error: Optional[GitLabError] = None
    for name in ("master", "main"):
        try:
            branch = client.get_branch(gitlab_path, name)
            commit = branch.get("commit") or {}
            sha = str(commit.get("id") or "")
            if not sha:
                continue
            return {
                "name": name,
                "sha": sha,
                "short_id": str(commit.get("short_id") or sha[:8]),
            }
        except GitLabError as exc:
            last_error = exc
            if exc.status_code != 404:
                raise
    raise VersionError(
        "仓库没有 master/main，无法基于主干创建 Tag。{0}".format(
            last_error or ""
        )
    )


def load_module_files(
    client: GitLabClient,
    gitlab_path: str,
    ref: str,
    modules: List[str],
) -> Dict[str, str]:
    """拉取各模块 oh-package / README / CHANGELOG；oh-package 缺失视为硬错误。"""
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


def plan_ensure_release_tag(
    client: GitLabClient,
    gitlab_path: str,
    tag: str,
    version: str,
) -> Dict[str, Any]:
    """dry-run 可调用：Tag 已在则 tag_created=False；否则准备主干升版 + 建 Tag。"""
    try:
        existing = client.get_tag(gitlab_path, tag)
        commit = existing.get("commit") or {}
        return {
            "tag": tag,
            "tag_created": False,
            "will_commit": False,
            "base_branch": "",
            "old_version": "",
            "new_version": version,
            "files": [],
            "actions": [],
            "commit": str(commit.get("id") or ""),
            "short_id": str(commit.get("short_id") or "")[:8],
        }
    except GitLabError as exc:
        if exc.status_code != 404:
            raise
    base = resolve_base_branch(client, gitlab_path)
    bootstrap_build_config = False
    try:
        build_config = client.get_file(gitlab_path, "build.config", base["sha"])
        modules = parse_build_modules(build_config)
    except GitLabError as exc:
        if exc.status_code != 404:
            raise
        modules = infer_build_modules(client, gitlab_path, base["sha"])
        build_config = default_build_config(modules)
        bootstrap_build_config = True
    if not modules:
        raise VersionError("build.config 没有 BUILD_MODULE，也无法从目录推断")
    files = load_module_files(client, gitlab_path, base["sha"], modules)
    old_version = current_version_from_modules(files, modules)
    sibling_names = []
    for module in modules:
        sibling_names.append(extract_oh_name(files["{0}/oh-package.json5".format(module)]))
    sibling_names = [name for name in sibling_names if name]
    changelog_note = "初始化项目" if old_version == version else "正式包"
    actions = filter_changed_actions(
        files,
        collect_module_actions(
            modules=modules,
            files=files,
            new_version=version,
            sibling_names=sibling_names,
            changelog_note=changelog_note,
        ),
    )
    if bootstrap_build_config:
        actions.insert(
            0,
            {
                "action": "create",
                "file_path": "build.config",
                "content": build_config,
            },
        )
    return {
        "tag": tag,
        "tag_created": True,
        "will_commit": bool(actions),
        "base_branch": base["name"],
        "old_version": old_version,
        "new_version": version,
        "files": [item["file_path"] for item in actions],
        "actions": actions,
        "commit": base["sha"],
        "short_id": base["short_id"],
        "message": "chore: release HAR {0}".format(version),
        "bootstrap_build_config": bootstrap_build_config,
    }


def trunk_release_version(client: GitLabClient, gitlab_path: str) -> str:
    """读主干各模块 version（新库打第一包时用）。"""
    base = resolve_base_branch(client, gitlab_path)
    try:
        build_config = client.get_file(gitlab_path, "build.config", base["sha"])
        modules = parse_build_modules(build_config)
    except GitLabError as exc:
        if exc.status_code != 404:
            raise
        modules = infer_build_modules(client, gitlab_path, base["sha"])
    if not modules:
        raise VersionError("无法读取 BUILD_MODULE")
    files = load_module_files(client, gitlab_path, base["sha"], modules)
    return current_version_from_modules(files, modules)


def apply_ensure_release_tag(
    client: GitLabClient, gitlab_path: str, plan: Dict[str, Any]
) -> Dict[str, Any]:
    """仅 --execute：可选 commit 主干，再 create_tag。tag 已存在则 no-op。"""
    if not plan.get("tag_created"):
        # Tag 已在远程：不改主干、不重建
        return plan
    ref = plan["base_branch"]
    if plan.get("will_commit"):
        # 先把 1.8.0 → 1.9.0 提交到主干，Tag 才能指到含 CHANGELOG 的 commit
        result = client.commit_actions(
            gitlab_path,
            plan["base_branch"],
            plan["message"],
            plan["actions"],
        )
        plan["commit"] = str(result.get("id") or plan["commit"])
        plan["short_id"] = str(result.get("short_id") or plan["short_id"])
        ref = plan["base_branch"]
    created = client.create_tag(
        gitlab_path,
        plan["tag"],
        ref,
        message=plan.get("message") or plan["tag"],
    )
    commit = created.get("commit") or {}
    if commit.get("id"):
        plan["commit"] = str(commit.get("id"))
        plan["short_id"] = str(commit.get("short_id") or "")[:8]
    return plan
