#!/usr/bin/env python3
"""子库批量建分支（串行，对齐 proj_slave）。

默认 dry-run；加 --execute 才写入。Token 仅来自环境变量。
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any, Dict, List, Optional

from gitlab_api import GitLabClient, GitLabError
from line_config import get_line, load_lines_config
from merge import resolve_batch_project_ids


def create_branch_one_project(
    client: GitLabClient,
    project_id: int,
    branch: str,
    ref: str,
    *,
    execute: bool,
) -> Dict[str, Any]:
    """对单仓创建分支。返回 status: ok|noop|error。"""
    result: Dict[str, Any] = {
        "project_id": project_id,
        "branch": branch,
        "ref": ref,
        "status": "error",
        "message": "",
        "actions": ["create_branch"],
    }

    try:
        client.get_branch(project_id, ref)
    except GitLabError as e:
        result["message"] = "基线分支不存在或不可用: {0} ({1})".format(
            ref, e.status_code
        )
        return result

    # 目标分支已存在 → noop（dry-run / execute 一致）
    try:
        client.get_branch(project_id, branch)
        result["status"] = "noop"
        result["message"] = "分支已存在: {0}".format(branch)
        result["actions"] = []
        return result
    except GitLabError as e:
        if e.status_code != 404:
            result["message"] = "检查目标分支失败: {0}".format(e)
            return result

    if not execute:
        result["status"] = "ok"
        result["message"] = "dry-run: 将从 {0} 创建 {1}".format(ref, branch)
        return result

    try:
        client.create_branch(project_id, branch, ref)
    except GitLabError as e:
        # 竞态：创建瞬间已存在
        body_l = (e.body or "").lower()
        if e.status_code in (400, 409) and "already" in body_l:
            result["status"] = "noop"
            result["message"] = "分支已存在: {0}".format(branch)
            return result
        result["message"] = "创建分支失败: {0}".format(e)
        return result

    result["status"] = "ok"
    result["message"] = "创建成功"
    return result


def _is_failure(status: str) -> bool:
    return status == "error"


def _print_human(results: List[Dict[str, Any]], *, execute: bool) -> None:
    mode = "execute" if execute else "dry-run"
    print("create_branch [{0}]".format(mode))
    for item in results:
        print(
            "  project_id={0} status={1} message={2}".format(
                item.get("project_id"),
                item.get("status"),
                item.get("message"),
            )
        )


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="子库批量建分支（默认 dry-run，--execute 才写入）"
    )
    parser.add_argument("--branch", required=True, help="新分支名")
    parser.add_argument(
        "--ref",
        required=True,
        help="基线分支名（经 get_branch 校验；须为已有分支，非任意 commit SHA）",
    )
    parser.add_argument(
        "--project-id",
        action="append",
        type=int,
        dest="project_ids",
        help="项目 id（可重复）；与 --group 二选一优先",
    )
    parser.add_argument(
        "--group",
        help="产线 groups 键名（如 business）；配合 --line",
    )
    parser.add_argument(
        "--line",
        default="middleschool",
        help="产线（默认 middleschool）",
    )
    parser.add_argument(
        "--execute",
        action="store_true",
        help="真正创建分支；默认仅校验 ref 并打印计划",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="以 JSON 输出结果列表",
    )
    args = parser.parse_args(argv)

    try:
        client = GitLabClient.from_env()
        config = load_lines_config()
        project_ids = resolve_batch_project_ids(
            client,
            config,
            project_ids=args.project_ids,
            group=args.group,
            line=args.line,
        )
    except GitLabError as e:
        if e.status_code == 0:
            print(e.body, file=sys.stderr)
        else:
            print("GitLab 错误: {0}".format(e), file=sys.stderr)
        return 1
    except ValueError as e:
        print(str(e), file=sys.stderr)
        return 1

    results: List[Dict[str, Any]] = []
    for pid in project_ids:
        results.append(
            create_branch_one_project(
                client, pid, args.branch, args.ref, execute=args.execute
            )
        )

    payload = {
        "line": args.line,
        "branch": args.branch,
        "ref": args.ref,
        "execute": args.execute,
        "results": results,
    }

    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        _print_human(results, execute=args.execute)
        if args.execute:
            ok_n = sum(1 for r in results if r["status"] == "ok")
            print("已执行: {0}/{1} ok".format(ok_n, len(results)))

    if any(_is_failure(r["status"]) for r in results):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
