#!/usr/bin/env python3
"""子库批量合并：建 MR → accept（串行，对齐 proj_slave）。

默认 dry-run；加 --execute 才写入。Token 仅来自环境变量。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from typing import Any, Dict, List, Optional, Union

from gitlab_api import GitLabClient, GitLabError
from line_config import get_line, load_lines_config


def parse_existing_mr_iid(message: Union[str, list, None]) -> Optional[int]:
    """从 GitLab 409 消息中解析已有 MR iid。

    例: ``Another open merge request already exists ... !11`` → ``11``。
    ``message`` 可为 str 或 list（GitLab 常见两种形态）。
    """
    texts: List[str] = []
    if message is None:
        return None
    if isinstance(message, list):
        for item in message:
            texts.append(str(item))
    else:
        texts.append(str(message))

    for text in texts:
        matches = re.findall(r"!(\d+)", text)
        if matches:
            return int(matches[-1])
        if "!" in text:
            tail = text.rsplit("!", 1)[-1].strip()
            m = re.match(r"(\d+)", tail)
            if m:
                return int(m.group(1))
    return None


def _message_from_error_body(body: str) -> Union[str, list, None]:
    if not body:
        return None
    try:
        data = json.loads(body)
    except ValueError:
        return body
    if isinstance(data, dict) and "message" in data:
        return data["message"]
    return body


def resolve_batch_project_ids(
    client: GitLabClient,
    config: Dict[str, Any],
    *,
    project_ids: Optional[List[int]],
    group: Optional[str],
    line: str,
) -> List[int]:
    """显式 --project-id 优先；否则按产线 --group 列出全部项目 id。"""
    if project_ids:
        return [int(pid) for pid in project_ids]

    if not group:
        raise ValueError("请提供 --project-id（可重复）或 --group")

    line_cfg = get_line(config, line)
    groups = line_cfg.get("groups") or {}
    if group not in groups:
        raise ValueError(
            "产线 {0} 中未知 group: {1}（可选: {2}）".format(
                line, group, ", ".join(sorted(groups.keys())) or "(无)"
            )
        )
    gid = int(groups[group])
    projects = client.list_group_projects(gid)
    ids: List[int] = []
    for proj in projects:
        if isinstance(proj, dict) and "id" in proj:
            ids.append(int(proj["id"]))
    if not ids:
        raise ValueError("group {0}（id={1}）下未找到项目".format(group, gid))
    return ids


def merge_one_project(
    client: GitLabClient,
    project_id: int,
    source: str,
    target: str,
    *,
    execute: bool,
) -> Dict[str, Any]:
    """对单仓执行 merge 计划或写入。返回 status: ok|conflict|noop|error。"""
    result: Dict[str, Any] = {
        "project_id": project_id,
        "source": source,
        "target": target,
        "status": "error",
        "mr_iid": None,
        "message": "",
        "actions": [],
    }

    try:
        client.get_branch(project_id, source)
    except GitLabError as e:
        result["message"] = "源分支不存在或不可用: {0} ({1})".format(
            source, e.status_code
        )
        return result

    try:
        client.get_branch(project_id, target)
    except GitLabError as e:
        result["message"] = "目标分支不存在或不可用: {0} ({1})".format(
            target, e.status_code
        )
        return result

    result["actions"] = ["create_mr", "accept_mr"]
    if not execute:
        result["status"] = "ok"
        result["message"] = "dry-run: 将创建 MR 并 accept"
        return result

    title = "{0} 请求合入：{1}".format(source, target)
    mr_iid: Optional[int] = None
    try:
        mr = client.create_merge_request(project_id, source, target, title)
        if isinstance(mr, dict) and mr.get("iid") is not None:
            mr_iid = int(mr["iid"])
    except GitLabError as e:
        if e.status_code == 409:
            mr_iid = parse_existing_mr_iid(_message_from_error_body(e.body))
            if mr_iid is None:
                result["message"] = "409 但未能解析已有 MR iid: {0}".format(
                    e.body[:200]
                )
                return result
        else:
            result["message"] = "创建 MR 失败: {0}".format(e)
            return result

    if mr_iid is None:
        result["message"] = "未能获取 MR iid"
        return result

    result["mr_iid"] = mr_iid
    try:
        client.accept_merge_request(project_id, mr_iid)
    except GitLabError as e:
        if e.status_code == 405:
            result["status"] = "noop"
            result["message"] = "不可自动合入（WIP 或无差异）"
            return result
        if e.status_code == 406:
            result["status"] = "conflict"
            result["message"] = "合并冲突，请先解决"
            return result
        result["message"] = "accept MR 失败: {0}".format(e)
        return result

    result["status"] = "ok"
    result["message"] = "合并成功"
    return result


def _is_failure(status: str) -> bool:
    return status in ("error", "conflict")


def _print_human(results: List[Dict[str, Any]], *, execute: bool) -> None:
    mode = "execute" if execute else "dry-run"
    print("merge [{0}]".format(mode))
    for item in results:
        print(
            "  project_id={0} status={1} mr_iid={2} message={3}".format(
                item.get("project_id"),
                item.get("status"),
                item.get("mr_iid"),
                item.get("message"),
            )
        )


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="子库批量合并（默认 dry-run，--execute 才写入）"
    )
    parser.add_argument("--source", required=True, help="源分支")
    parser.add_argument("--target", required=True, help="目标分支")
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
        help="真正创建并 accept MR；默认仅校验分支并打印计划",
    )
    parser.add_argument(
        "--fail-fast",
        action="store_true",
        help="遇 error/conflict 立即停止后续仓库",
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
    stopped_early = False
    for pid in project_ids:
        item = merge_one_project(
            client, pid, args.source, args.target, execute=args.execute
        )
        results.append(item)
        if args.fail_fast and _is_failure(item["status"]):
            stopped_early = True
            break

    payload = {
        "line": args.line,
        "source": args.source,
        "target": args.target,
        "execute": args.execute,
        "fail_fast": args.fail_fast,
        "stopped_early": stopped_early,
        "results": results,
    }

    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        _print_human(results, execute=args.execute)
        if stopped_early:
            print("  (fail-fast: 已停止后续仓库)")
        if args.execute:
            ok_n = sum(1 for r in results if r["status"] == "ok")
            print("已执行: {0}/{1} ok".format(ok_n, len(results)))

    if any(_is_failure(r["status"]) for r in results):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
