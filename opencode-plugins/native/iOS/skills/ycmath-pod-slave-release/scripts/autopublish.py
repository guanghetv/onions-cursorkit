#!/usr/bin/env python3
"""本地 :path Pod 一键发版编排：扫描 → 算版本 →（可选）执行 publish → 写回 Podfile。

默认 dry-run；加 --execute 才对子库 git / GitLab 写入。
主工程 Podfile 仅在全部成功项上一次写盘；**永不** git commit 主仓。
Token：环境变量优先，否则读 config/gitlab.json（与 publish 一致，dry-run 亦需）。
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from gitlab_api import GitLabClient, GitLabError
from line_config import load_lines_config
from local_git import (
    LocalGitError,
    commit_all_if_dirty,
    current_branch,
    diff_stat_since,
    is_git_repo,
    list_tags,
    list_tags_including_remote,
)
from podfile_path_utils import LocalPodRef, rewrite_path_to_version, scan_path_pods
from podspec_utils import bump_podspec_version, read_podspec_version
from publish import PublishError, build_publish_plan, execute_publish
from version_bump import (
    bump_platform_version,
    detect_host_marketing_version,
    next_business_version,
    parse_semver3,
    suggest_platform_bump,
    uses_host_version_scheme,
)

DEFAULT_HOST_PROJECT_FILE = "YCMath-iOS.xcodeproj/project.pbxproj"


class AutopublishError(Exception):
    """编排失败（门禁 / 本地 git / 业务逻辑）。"""


def _latest_semver3(tags: List[str]) -> Optional[str]:
    best: Optional[str] = None
    best_t: Optional[Tuple[int, int, int]] = None
    for tag in tags:
        parsed = parse_semver3(tag)
        if parsed is None:
            continue
        if best_t is None or parsed > best_t:
            best_t = parsed
            best = tag
    return best


def _read_local_podspec_version(root: Path, name: str) -> str:
    """从本地 ``{name}.podspec`` 读取当前 ``s.version`` / ``spec.version``。"""
    podspec = Path(root) / "{0}.podspec".format(name)
    if not podspec.is_file():
        raise AutopublishError("找不到 podspec: {0}".format(podspec))
    return read_podspec_version(podspec.read_text(encoding="utf-8"))


def _resolve_platform_bump(
    root: Path,
    name: str,
    tags: List[str],
    *,
    bump: Optional[str],
) -> Tuple[str, str, str]:
    """中台库：返回 (base, level, reason)。

    无上一 semver tag 时：base 取本地 podspec 版本；不跑
    ``diff_stat_since(None)``（空树 diff 会误判为巨大 minor），
    启发式固定 patch，reason 说明无上一 tag / 强制发版。
    """
    last = _latest_semver3(tags)
    if last is None:
        base = _read_local_podspec_version(root, name)
        if bump in ("patch", "minor"):
            return base, bump, "CLI --bump={0} 强制".format(bump)
        return base, "patch", "无上一 tag，强制发版默认 patch"

    base = last
    if bump in ("patch", "minor"):
        return base, bump, "CLI --bump={0} 强制".format(bump)
    level, reason = suggest_platform_bump(diff_stat_since(root, last))
    return base, level, reason


def _resolve_business_tag(
    root: Path,
    name: str,
    tags: List[str],
    *,
    host_version: Optional[str],
) -> Tuple[str, str, str]:
    """按历史 Tag 格式计算业务库版本，返回 (tag, level, reason)。"""
    if uses_host_version_scheme(tags):
        if not host_version:
            raise AutopublishError(
                "业务库 {0} 使用主工程四段号，需要 host_version".format(name)
            )
        return (
            next_business_version(host_version, tags),
            "business",
            "历史 Tag 采用 7.x.0.N，基于 host {0}".format(host_version),
        )

    last = _latest_semver3(tags)
    if last is None:
        last = _read_local_podspec_version(root, name)
        source = "无三段式 Tag，基于 podspec {0}".format(last)
    else:
        source = "历史 Tag 采用三段式，基于 {0}".format(last)
    return (
        bump_platform_version(last, "minor"),
        "minor",
        "{0} 升级 minor".format(source),
    )


def _rewrite_line(name: str, version: str, *, is_binary_pod: bool) -> str:
    keyword = "binary_pod" if is_binary_pod else "pod"
    return "{0} '{1}', '{2}'".format(keyword, name, version)


def _resolve_host_version(
    host_repo: Path,
    *,
    host_version: Optional[str],
    host_project_file: Optional[Path],
    need: bool,
) -> Optional[str]:
    if not need:
        return host_version
    if host_version:
        return host_version
    pbx = host_project_file
    if pbx is None:
        pbx = host_repo / DEFAULT_HOST_PROJECT_FILE
    else:
        pbx = Path(pbx)
        if not pbx.is_absolute():
            pbx = host_repo / pbx
    if not pbx.is_file():
        raise AutopublishError(
            "需要业务库版本但未提供 host_version，且找不到工程文件: {0}".format(pbx)
        )
    content = pbx.read_text(encoding="utf-8")
    return detect_host_marketing_version(content)


def _plan_one_pod(
    ref: LocalPodRef,
    *,
    host_version: Optional[str],
    bump: Optional[str],
) -> Dict[str, Any]:
    item: Dict[str, Any] = {
        "name": ref.name,
        "kind": ref.kind,
        "path": ref.path,
        "branch_action": None,
        "tag": None,
        "bump_level": None,
        "bump_reason": None,
        "publish_branch": None,
        "podfile_rewrite": None,
        "status": "planned",
        "error": None,
    }
    root = Path(ref.path)
    try:
        if not is_git_repo(root):
            raise AutopublishError("不是 git 仓库: {0}".format(root))

        cur = current_branch(root)
        item["publish_branch"] = cur
        item["branch_action"] = (
            "noop" if cur in ("main", "master") else "direct_tag"
        )

        if ref.kind == "business":
            tags = list_tags_including_remote(root)
            tag, level, reason = _resolve_business_tag(
                root,
                ref.name,
                tags,
                host_version=host_version,
            )
            item["tag"] = tag
            item["bump_level"] = level
            item["bump_reason"] = reason
        else:
            tags = list_tags(root)
            base, level, reason = _resolve_platform_bump(
                root, ref.name, tags, bump=bump
            )
            tag = bump_platform_version(base, level)
            item["tag"] = tag
            item["bump_level"] = level
            item["bump_reason"] = reason

        item["podfile_rewrite"] = _rewrite_line(
            ref.name, item["tag"], is_binary_pod=ref.is_binary_pod
        )
    except (AutopublishError, LocalGitError, ValueError) as e:
        item["status"] = "error"
        item["error"] = str(e)
    return item


def build_autopublish_plan(
    host_repo: Path,
    *,
    podfile: Path,
    line: str,
    names: Optional[List[str]],
    client: Any,
    host_version: Optional[str],
    bump: Optional[str] = None,
    host_project_file: Optional[Path] = None,
) -> Dict[str, Any]:
    """扫描本地 :path Pod，计算发版计划（不写入）。

    ``client`` 保留与 publish 一致的注入点；计划阶段仅用本地 git / 版本算法。
    """
    _ = client  # plan 阶段不调用 GitLab；execute 再用
    host_repo = Path(host_repo)
    podfile = Path(podfile)
    content = podfile.read_text(encoding="utf-8")
    refs = scan_path_pods(content, repo_root=host_repo)

    if names:
        wanted = set(names)
        refs = [r for r in refs if r.name in wanted]
        missing = wanted - {r.name for r in refs}
        if missing:
            raise AutopublishError(
                "Podfile 中未找到 :path 依赖: {0}".format(", ".join(sorted(missing)))
            )

    need_host = any(r.kind == "business" for r in refs)
    resolved_host = _resolve_host_version(
        host_repo,
        host_version=host_version,
        host_project_file=host_project_file,
        need=need_host,
    )

    pods = [
        _plan_one_pod(ref, host_version=resolved_host, bump=bump) for ref in refs
    ]

    result: Dict[str, Any] = {"pods": pods, "line": line}
    if resolved_host:
        result["host_version"] = resolved_host
    return result


def _git_push(path: Path) -> None:
    result = subprocess.run(
        ["git", "-C", str(path), "push", "-u", "origin", "HEAD"],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "").strip()
        raise LocalGitError(
            "git push 失败（exit {0}）: {1}".format(result.returncode, detail)
        )


def _local_bump_podspec(path: Path, name: str, tag: str) -> bool:
    """本地 bump ``{name}.podspec``；若改了则 commit。返回是否产生 bump commit。"""
    podspec = Path(path) / "{0}.podspec".format(name)
    if not podspec.is_file():
        raise AutopublishError("找不到 podspec: {0}".format(podspec))
    raw = podspec.read_text(encoding="utf-8")
    new_content, matched = bump_podspec_version(raw, tag)
    if matched:
        return False
    podspec.write_text(new_content, encoding="utf-8")
    return commit_all_if_dirty(
        path, "chore: bump {0} to {1}".format(name, tag)
    )


def _is_binary_rewrite(rewrite: Optional[str]) -> bool:
    return bool(rewrite) and rewrite.strip().startswith("binary_pod")


def execute_one_pod(
    client: GitLabClient,
    config: Dict[str, Any],
    pod_item: Dict[str, Any],
    *,
    line: str,
    host_version: Optional[str] = None,
) -> Dict[str, Any]:
    """对单个 planned pod 执行发版；成功返回带 status=ok 的副本。"""
    out = dict(pod_item)
    if out.get("status") != "planned":
        out["status"] = "error"
        out["error"] = out.get("error") or "跳过：计划状态非 planned"
        return out

    root = Path(out["path"])
    name = out["name"]
    is_binary = _is_binary_rewrite(pod_item.get("podfile_rewrite"))
    try:
        commit_all_if_dirty(root, "chore: autopublish prepare {0}".format(name))
        publish_branch = current_branch(root)
        out["publish_branch"] = publish_branch
        out["branch_action"] = (
            "noop" if publish_branch in ("main", "master") else "direct_tag"
        )

        # Step 3：算 tag（与 plan 同算法，直接基于当前分支）
        if out["kind"] == "business":
            tags = list_tags_including_remote(root)
            tag, level, reason = _resolve_business_tag(
                root,
                name,
                tags,
                host_version=host_version,
            )
            out["bump_level"] = level
            out["bump_reason"] = reason
        else:
            tags = list_tags(root)
            planned_level = out.get("bump_level")
            bump_arg = (
                planned_level if planned_level in ("patch", "minor") else None
            )
            base, level, reason = _resolve_platform_bump(
                root, name, tags, bump=bump_arg
            )
            out["bump_reason"] = reason
            tag = bump_platform_version(base, level)
            out["bump_level"] = level

        out["tag"] = tag
        out["podfile_rewrite"] = _rewrite_line(
            name, tag, is_binary_pod=is_binary
        )

        _local_bump_podspec(root, name, tag)
        _git_push(root)

        pub_plan = build_publish_plan(
            client,
            config,
            name=name,
            branch=publish_branch,
            tag=tag,
            line=line,
            project_id=None,
        )
        execute_publish(client, pub_plan)
        out["status"] = "ok"
        out["error"] = None
    except (AutopublishError, LocalGitError, PublishError, GitLabError, ValueError) as e:
        out["status"] = "error"
        out["error"] = str(e)
    return out


def apply_podfile_rewrites(
    content: str, successes: List[Dict[str, Any]]
) -> Tuple[str, List[str]]:
    """对成功项依次 rewrite_path_to_version；返回 (新内容, 已改名列表)。"""
    changed_names: List[str] = []
    new_content = content
    for item in successes:
        name = item["name"]
        tag = item["tag"]
        new_content, changed = rewrite_path_to_version(new_content, name, tag)
        if changed:
            changed_names.append(name)
    return new_content, changed_names


def _print_human(plan: Dict[str, Any], *, execute: bool) -> None:
    mode = "execute" if execute else "dry-run"
    print("autopublish [{0}]".format(mode))
    if plan.get("host_version"):
        print("  host_version: {0}".format(plan["host_version"]))
    print("  line: {0}".format(plan.get("line")))
    pods = plan.get("pods") or []
    errors = 0
    for pod in pods:
        status = pod.get("status")
        if status == "error":
            errors += 1
        print(
            "  - {0} ({1}) tag={2} bump={3} branch={4} action={5} status={6}".format(
                pod.get("name"),
                pod.get("kind"),
                pod.get("tag"),
                pod.get("bump_level"),
                pod.get("publish_branch"),
                pod.get("branch_action"),
                status,
            )
        )
        if pod.get("bump_reason"):
            print("      reason: {0}".format(pod["bump_reason"]))
        if pod.get("error"):
            print("      error: {0}".format(pod["error"]))
        if pod.get("podfile_rewrite"):
            print("      rewrite: {0}".format(pod["podfile_rewrite"]))
    print("  summary: {0} pods, {1} errors".format(len(pods), errors))


def _plan_for_json(plan: Dict[str, Any]) -> Dict[str, Any]:
    return plan


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="本地 :path Pod 一键发版（默认 dry-run，--execute 才写入子库）"
    )
    parser.add_argument(
        "--podfile",
        type=Path,
        default=None,
        help="主工程 Podfile（默认 cwd/Podfile）",
    )
    parser.add_argument(
        "--line",
        default="middleschool",
        help="产线（默认 middleschool）",
    )
    parser.add_argument(
        "--name",
        action="append",
        default=None,
        help="仅处理指定 pod（可重复）；默认全部 :path",
    )
    parser.add_argument(
        "--host-project-file",
        type=Path,
        default=None,
        help="用于探测 MARKETING_VERSION 的 pbxproj（相对 host 仓根）",
    )
    parser.add_argument(
        "--bump",
        choices=("patch", "minor"),
        default=None,
        help="强制中台库 bump 级别（默认启发式 suggest）",
    )
    parser.add_argument(
        "--execute",
        action="store_true",
        help="真正对子库 commit/push/publish，并写回主工程 Podfile",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="以 JSON 输出计划/结果",
    )
    args = parser.parse_args(argv)

    podfile = args.podfile if args.podfile is not None else Path.cwd() / "Podfile"
    podfile = Path(podfile)
    if not podfile.is_file():
        print("找不到 Podfile: {0}".format(podfile), file=sys.stderr)
        return 1

    host_repo = podfile.resolve().parent

    try:
        client = GitLabClient.from_env()
        config = load_lines_config()
        plan = build_autopublish_plan(
            host_repo,
            podfile=podfile,
            line=args.line,
            names=args.name,
            client=client,
            host_version=None,
            bump=args.bump,
            host_project_file=args.host_project_file,
        )
    except GitLabError as e:
        if e.status_code == 0:
            print(e.body, file=sys.stderr)
        else:
            print("GitLab 错误: {0}".format(e), file=sys.stderr)
        return 1
    except (AutopublishError, ValueError) as e:
        print(str(e), file=sys.stderr)
        return 1

    if not args.execute:
        if args.json:
            print(json.dumps(_plan_for_json(plan), ensure_ascii=False, indent=2))
        else:
            _print_human(plan, execute=False)
        return 0

    # execute：逐库执行
    results: List[Dict[str, Any]] = []
    any_fail = False
    for pod in plan.get("pods") or []:
        if pod.get("status") == "error":
            results.append(pod)
            any_fail = True
            continue
        done = execute_one_pod(
            client,
            config,
            pod,
            line=args.line,
            host_version=plan.get("host_version"),
        )
        results.append(done)
        if done.get("status") != "ok":
            any_fail = True

    successes = [p for p in results if p.get("status") == "ok" and p.get("tag")]
    rewritten: List[str] = []
    if successes:
        original = podfile.read_text(encoding="utf-8")
        new_content, rewritten = apply_podfile_rewrites(original, successes)
        if rewritten:
            podfile.write_text(new_content, encoding="utf-8")

    out_plan = dict(plan)
    out_plan["pods"] = results
    out_plan["podfile_rewritten"] = rewritten

    if args.json:
        print(json.dumps(_plan_for_json(out_plan), ensure_ascii=False, indent=2))
    else:
        _print_human(out_plan, execute=True)
        if rewritten:
            print("已写回 Podfile: {0}".format(", ".join(rewritten)))
        else:
            print("未改写 Podfile（无成功项或内容未变）")

    return 1 if any_fail else 0


if __name__ == "__main__":
    sys.exit(main())
