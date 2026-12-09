#!/usr/bin/env python3
"""Autopublish 本地 git 助手：状态、diff、提交与 Tag 版本计算。"""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Dict, List, Optional

class LocalGitError(Exception):
    """本地 git 操作失败（含 merge 冲突、无默认分支等）。"""


def _run_git(
    path: Path,
    *args: str,
    check: bool = True,
) -> subprocess.CompletedProcess:
    result = subprocess.run(
        ["git", "-C", str(path), *args],
        capture_output=True,
        text=True,
        check=False,
    )
    if check and result.returncode != 0:
        detail = (result.stderr or result.stdout or "").strip()
        raise LocalGitError(
            f"git {' '.join(args)} 失败（exit {result.returncode}）: {detail}"
        )
    return result


def _empty_tree_oid(path: Path) -> str:
    """写入并返回空 tree oid（新仓亦可用）。"""
    result = _run_git(path, "hash-object", "-w", "-t", "tree", "/dev/null")
    return result.stdout.strip()


def is_git_repo(path: Path) -> bool:
    """``path`` 是否为 git 工作区。"""
    result = _run_git(
        Path(path),
        "rev-parse",
        "--is-inside-work-tree",
        check=False,
    )
    return result.returncode == 0 and result.stdout.strip() == "true"


def git_status_porcelain(path: Path) -> str:
    """``git status --porcelain`` 原文（可能含尾换行）。"""
    result = _run_git(Path(path), "status", "--porcelain")
    return result.stdout


def current_branch(path: Path) -> str:
    """当前分支名（``HEAD`` 解引用）。"""
    result = _run_git(Path(path), "rev-parse", "--abbrev-ref", "HEAD")
    branch = result.stdout.strip()
    if not branch or branch == "HEAD":
        raise LocalGitError("无法解析当前分支（detached HEAD？）")
    return branch


def list_tags(path: Path) -> List[str]:
    """列出本地 tag（排序后）。"""
    result = _run_git(Path(path), "tag", "--list")
    tags = [line.strip() for line in result.stdout.splitlines() if line.strip()]
    return sorted(tags)


def _parse_ls_remote_tags(output: str) -> List[str]:
    """解析 ``git ls-remote --tags`` 输出；忽略剥皮 ``^{}`` 行。"""
    tags: List[str] = []
    for line in output.splitlines():
        line = line.strip()
        if not line:
            continue
        parts = line.split()
        if len(parts) < 2:
            continue
        ref = parts[1]
        if not ref.startswith("refs/tags/"):
            continue
        if ref.endswith("^{}"):
            continue
        tags.append(ref[len("refs/tags/") :])
    return tags


def list_tags_including_remote(path: Path, remote: str = "origin") -> List[str]:
    """本地 tag 与远端 tag 的并集（用于业务四段号）。

    以本地 ``git tag --list`` 为准；若存在 ``origin``（或指定 remote），
    再廉价地跑 ``git ls-remote --tags`` 取远端并集。
    ls-remote 失败（网络/鉴权/远端不可达）时回退为仅本地 tag，不抛错。
    """
    root = Path(path)
    local = list_tags(root)
    remote_url = _run_git(root, "remote", "get-url", remote, check=False)
    if remote_url.returncode != 0:
        return local
    ls = _run_git(root, "ls-remote", "--tags", remote, check=False)
    if ls.returncode != 0:
        # ls-remote 失败则仅用本地，避免发版计划被网络抖动阻断
        return local
    remote_tags = _parse_ls_remote_tags(ls.stdout)
    return sorted(set(local) | set(remote_tags))


def _parse_numstat(output: str) -> Dict:
    files_changed = 0
    insertions = 0
    deletions = 0
    paths: List[str] = []
    for line in output.splitlines():
        line = line.strip()
        if not line:
            continue
        parts = line.split("\t")
        if len(parts) < 3:
            continue
        added, deleted, file_path = parts[0], parts[1], parts[2]
        files_changed += 1
        paths.append(file_path)
        if added != "-" and added.isdigit():
            insertions += int(added)
        if deleted != "-" and deleted.isdigit():
            deletions += int(deleted)
    return {
        "files_changed": files_changed,
        "insertions": insertions,
        "deletions": deletions,
        "paths": paths,
    }


def diff_stat_since(path: Path, ref: Optional[str]) -> dict:
    """自 ``ref``（上一 tag）或空树起的 numstat 汇总。

    ``ref`` 为 ``None`` 时对比空树与工作区（相对 ``HEAD`` 的已跟踪变更 +
    以 ``HEAD`` 为基的已提交内容通过空树→工作区体现）。
    """
    root = Path(path)
    base = ref if ref is not None else _empty_tree_oid(root)
    # 与工作区对比：含未提交改动；已跟踪文件相对 base 的完整内容差
    result = _run_git(root, "diff", "--numstat", base)
    return _parse_numstat(result.stdout)


def commit_all_if_dirty(path: Path, message: str) -> bool:
    """若工作区 dirty：``git add -A`` + commit；返回是否产生 commit。"""
    root = Path(path)
    if not git_status_porcelain(root).strip():
        return False
    _run_git(root, "add", "-A")
    # add 后若仍无 staged（极少见），再查一次
    staged = _run_git(root, "diff", "--cached", "--name-only")
    if not staged.stdout.strip() and not git_status_porcelain(root).strip():
        return False
    _run_git(root, "commit", "-m", message)
    return True


