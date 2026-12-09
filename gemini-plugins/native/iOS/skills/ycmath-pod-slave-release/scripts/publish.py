#!/usr/bin/env python3
"""子库 CocoaPods 发版：拉 podspec → bump → 检查 specs → dry-run / execute。

默认 dry-run；加 --execute 才写仓库（commit / tag / push specs）。
Token：环境变量优先，否则读 config/gitlab.json。
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any, Dict, List, Optional

from gitlab_api import GitLabClient, GitLabError
from line_config import (
    get_line,
    load_lines_config,
    resolve_pod_name,
    resolve_specs_project_id,
)
from podspec_utils import bump_podspec_version


class PublishError(Exception):
    """发版计划或执行失败（业务门禁，非 HTTP）。"""


def _group_ids(line_cfg: Dict[str, Any]) -> List[int]:
    groups = line_cfg.get("groups") or {}
    return [int(v) for v in groups.values()]


def build_publish_plan(
    client: GitLabClient,
    config: Dict[str, Any],
    *,
    name: str,
    branch: str,
    tag: str,
    line: str = "middleschool",
    project_id: Optional[int] = None,
) -> Dict[str, Any]:
    """解析产线 / pod / project，拉 podspec 并检查 specs，返回可执行计划。

    specs 路径已存在时抛 PublishError。
    """
    line_cfg = get_line(config, line)
    aliases = line_cfg.get("name_aliases") or {}
    pod_name = resolve_pod_name(name, aliases)
    specs_project_id = resolve_specs_project_id(config, line_cfg, pod_name)

    resolved_project_id = project_id
    if resolved_project_id is None:
        found = client.find_project_in_groups(_group_ids(line_cfg), pod_name)
        if not found or not isinstance(found, dict) or "id" not in found:
            raise PublishError(
                "在产线 {0} 的 groups 中未找到同名项目: {1}".format(line, pod_name)
            )
        resolved_project_id = int(found["id"])
    else:
        resolved_project_id = int(resolved_project_id)

    podspec_path = "{0}.podspec".format(pod_name)
    raw = client.get_raw_file(resolved_project_id, podspec_path, branch)
    new_content, matched = bump_podspec_version(raw, tag)
    podspec_needs_update = not matched

    specs_path = "{0}/{1}/{0}.podspec".format(pod_name, tag)
    if client.file_exists(specs_project_id, specs_path, "master"):
        raise PublishError(
            "specs 已存在，拒绝覆盖: {0} @ master (project {1})".format(
                specs_path, specs_project_id
            )
        )

    actions: List[str] = []
    if podspec_needs_update:
        actions.append("update_podspec")
    actions.extend(["create_tag", "push_specs"])

    return {
        "line": line,
        "pod_name": pod_name,
        "project_id": resolved_project_id,
        "branch": branch,
        "tag": tag,
        "specs_project_id": specs_project_id,
        "podspec_needs_update": podspec_needs_update,
        "podspec_path": podspec_path,
        "specs_path": specs_path,
        "actions": actions,
        "podspec_content": new_content,
    }


def execute_publish(client: GitLabClient, plan: Dict[str, Any]) -> None:
    """按计划写 GitLab：可选更新 podspec → create_tag → specs create。"""
    pod_name = plan["pod_name"]
    project_id = plan["project_id"]
    branch = plan["branch"]
    tag = plan["tag"]
    content = plan["podspec_content"]
    podspec_path = plan.get("podspec_path") or "{0}.podspec".format(pod_name)

    if plan.get("podspec_needs_update"):
        client.commit_actions(
            project_id,
            branch,
            "chore: bump {0} to {1}".format(pod_name, tag),
            [
                {
                    "action": "update",
                    "file_path": podspec_path,
                    "content": content,
                }
            ],
        )

    client.create_tag(project_id, tag, branch)

    client.commit_actions(
        plan["specs_project_id"],
        "master",
        "chore: add {0} {1}".format(pod_name, tag),
        [
            {
                "action": "create",
                "file_path": plan["specs_path"],
                "content": content,
            }
        ],
    )


def _plan_for_display(plan: Dict[str, Any]) -> Dict[str, Any]:
    """人类 / JSON 输出：去掉大段 podspec 内容。"""
    out = {k: v for k, v in plan.items() if k != "podspec_content"}
    return out


def _print_human(plan: Dict[str, Any], *, execute: bool) -> None:
    mode = "execute" if execute else "dry-run"
    print("publish [{0}]".format(mode))
    display = _plan_for_display(plan)
    for key in (
        "line",
        "pod_name",
        "project_id",
        "branch",
        "tag",
        "specs_project_id",
        "podspec_needs_update",
        "specs_path",
        "actions",
    ):
        if key in display:
            print("  {0}: {1}".format(key, display[key]))


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="子库 CocoaPods 发版（默认 dry-run，--execute 才写入）"
    )
    parser.add_argument("--name", required=True, help="pod 名或 alias")
    parser.add_argument("--branch", required=True, help="源分支（打 tag 的 ref）")
    parser.add_argument("--tag", required=True, help="目标版本 tag")
    parser.add_argument(
        "--line",
        default="middleschool",
        help="产线（默认 middleschool）",
    )
    parser.add_argument(
        "--project-id",
        type=int,
        default=None,
        help="显式 GitLab project id（省略则在 line.groups 内按名查找）",
    )
    parser.add_argument(
        "--execute",
        action="store_true",
        help="真正写入（commit / tag / specs）；默认仅打印计划",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="以 JSON 输出计划（不含 podspec 全文）",
    )
    args = parser.parse_args(argv)

    try:
        client = GitLabClient.from_env()
        config = load_lines_config()
        plan = build_publish_plan(
            client,
            config,
            name=args.name,
            branch=args.branch,
            tag=args.tag,
            line=args.line,
            project_id=args.project_id,
        )
    except GitLabError as e:
        if e.status_code == 0:
            print(e.body, file=sys.stderr)
        else:
            print("GitLab 错误: {0}".format(e), file=sys.stderr)
        return 1
    except (PublishError, ValueError) as e:
        print(str(e), file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(_plan_for_display(plan), ensure_ascii=False, indent=2))
    else:
        _print_human(plan, execute=args.execute)

    if not args.execute:
        return 0

    try:
        execute_publish(client, plan)
    except GitLabError as e:
        print("执行失败 GitLab 错误: {0}".format(e), file=sys.stderr)
        return 1
    except PublishError as e:
        print(str(e), file=sys.stderr)
        return 1

    if not args.json:
        print("已执行: {0}".format(", ".join(plan["actions"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
