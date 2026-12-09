#!/usr/bin/env python3
"""主工程 Podfile 集成：按产线更新指定 pod 版本。

默认 dry-run；加 --execute 才 commit 更新 Podfile。
Token：环境变量优先，否则读 config/gitlab.json。
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any, Dict, List, Optional

from gitlab_api import GitLabClient, GitLabError
from line_config import get_line, load_lines_config, resolve_pod_name
from podfile_utils import update_podfile_version


class IntegrateError(Exception):
    """集成计划或执行失败（业务门禁，非 HTTP）。"""


def build_integrate_plan(
    client: GitLabClient,
    config: Dict[str, Any],
    *,
    name: str,
    branch: str,
    tag: str,
    line: str = "middleschool",
) -> Dict[str, Any]:
    """拉取主工程 Podfile 并计算版本更新计划。"""
    line_cfg = get_line(config, line)
    aliases = line_cfg.get("name_aliases") or {}
    pod_name = resolve_pod_name(name, aliases)

    host_project_id = int(line_cfg["host_project_id"])
    host_podfile_path = str(line_cfg["host_podfile_path"])

    raw = client.get_raw_file(host_project_id, host_podfile_path, branch)
    new_content, status = update_podfile_version(raw, pod_name, tag)

    actions: List[str] = []
    if status == "updated":
        actions.append("update_podfile")

    return {
        "line": line,
        "pod_name": pod_name,
        "host_project_id": host_project_id,
        "host_podfile_path": host_podfile_path,
        "branch": branch,
        "tag": tag,
        "status": status,
        "actions": actions,
        "podfile_content": new_content,
        "podfile_before": raw,
    }


def execute_integrate(client: GitLabClient, plan: Dict[str, Any]) -> None:
    """按计划 commit 更新主工程 Podfile。"""
    if plan.get("status") != "updated":
        raise IntegrateError("当前状态无需写入: {0}".format(plan.get("status")))

    client.commit_actions(
        plan["host_project_id"],
        plan["branch"],
        "chore: bump {0} to {1} in Podfile".format(plan["pod_name"], plan["tag"]),
        [
            {
                "action": "update",
                "file_path": plan["host_podfile_path"],
                "content": plan["podfile_content"],
            }
        ],
    )


def _plan_for_display(plan: Dict[str, Any]) -> Dict[str, Any]:
    """人类 / JSON 输出：去掉大段 Podfile 内容。"""
    return {
        k: v
        for k, v in plan.items()
        if k not in ("podfile_content", "podfile_before")
    }


def _diff_summary(plan: Dict[str, Any]) -> str:
    """从 before/after 提取该 pod 相关行的简要 diff。"""
    pod_name = plan["pod_name"]
    needle = "'{0}'".format(pod_name)
    before_lines = [
        ln for ln in plan.get("podfile_before", "").splitlines() if needle in ln
    ]
    after_lines = [
        ln for ln in plan.get("podfile_content", "").splitlines() if needle in ln
    ]
    parts = []
    for old, new in zip(before_lines, after_lines):
        if old != new:
            parts.append("- {0}".format(old.strip()))
            parts.append("+ {0}".format(new.strip()))
    if not parts and before_lines:
        parts.append(before_lines[0].strip())
    return "\n".join(parts) if parts else "(无行级差异)"


def _print_human(plan: Dict[str, Any], *, execute: bool) -> None:
    mode = "execute" if execute else "dry-run"
    print("integrate [{0}]".format(mode))
    display = _plan_for_display(plan)
    for key in (
        "line",
        "pod_name",
        "host_project_id",
        "host_podfile_path",
        "branch",
        "tag",
        "status",
        "actions",
    ):
        if key in display:
            print("  {0}: {1}".format(key, display[key]))
    if plan.get("status") == "updated":
        print("  diff:")
        for line in _diff_summary(plan).splitlines():
            print("    {0}".format(line))
    elif plan.get("status") == "unchanged":
        print("  message: Podfile 中 {0} 已是 {1}，无需更新".format(
            plan["pod_name"], plan["tag"]
        ))
    elif plan.get("status") == "missing":
        print("  message: Podfile 中未找到 pod '{0}'，请先手加".format(
            plan["pod_name"]
        ))


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="主工程 Podfile 集成（默认 dry-run，--execute 才写入）"
    )
    parser.add_argument("--name", required=True, help="pod 名或 alias")
    parser.add_argument("--tag", required=True, help="目标版本")
    parser.add_argument(
        "--branch",
        required=True,
        help="主工程分支（拉取 / 提交 Podfile 的 ref）",
    )
    parser.add_argument(
        "--line",
        default="middleschool",
        help="产线（默认 middleschool）",
    )
    parser.add_argument(
        "--execute",
        action="store_true",
        help="真正写入（commit Podfile）；默认仅打印计划 / diff",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="以 JSON 输出计划（不含 Podfile 全文）",
    )
    args = parser.parse_args(argv)

    try:
        client = GitLabClient.from_env()
        config = load_lines_config()
        plan = build_integrate_plan(
            client,
            config,
            name=args.name,
            branch=args.branch,
            tag=args.tag,
            line=args.line,
        )
    except GitLabError as e:
        if e.status_code == 0:
            print(e.body, file=sys.stderr)
        else:
            print("GitLab 错误: {0}".format(e), file=sys.stderr)
        return 1
    except (IntegrateError, ValueError) as e:
        print(str(e), file=sys.stderr)
        return 1

    status = plan["status"]

    if args.json:
        print(json.dumps(_plan_for_display(plan), ensure_ascii=False, indent=2))
    else:
        _print_human(plan, execute=args.execute)

    if status == "missing":
        if not args.json:
            print("Podfile 中未找到该 pod，请先手加", file=sys.stderr)
        return 2

    if status == "unchanged":
        return 0

    if not args.execute:
        return 0

    try:
        execute_integrate(client, plan)
    except GitLabError as e:
        print("执行失败 GitLab 错误: {0}".format(e), file=sys.stderr)
        return 1
    except IntegrateError as e:
        print(str(e), file=sys.stderr)
        return 1

    if not args.json:
        print("已执行: {0}".format(", ".join(plan["actions"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
