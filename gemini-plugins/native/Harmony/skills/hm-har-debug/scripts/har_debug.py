"""HAR 调试包入口：门禁 →（可选）最新 commit 升版 → dry-run / 触发 Jenkins har-debug。

对应斜杠命令：
  /hm-har-debug <库> <分支>   指定分支，不改版本文件
  /hm-har-debug <库>           最新 commit → 升版 → 打包

默认 --pipeline debug。默认 dry-run；--execute 才写 GitLab 并 POST。
调试包 version 第三位不能是 0；主干上的升版会落到 feat/har-debug。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

from gitlab_client import GitLabClient, GitLabError
from jenkins_client import JenkinsClient, JenkinsError, load_jenkins_config
from debug_prepare import apply_version_bump, plan_version_bump
from version_bump import VersionError


class ReleaseError(Exception):
    """发版计划或门禁失败。"""


# 允许 1.6.0 / v1.6.0 / TAG_V1.6.0。Jenkins checkout 用原始 Tag 名。
VERSION_IN_TAG_RE = re.compile(
    r"^(?:TAG[_-]?V|v)?(\d+)\.(\d+)\.(\d+)$",
    re.IGNORECASE,
)


def validate_tag(raw: str) -> str:
    """正式 Tag 校验（本入口极少用；保留以便 compose_params 走 release）。"""
    tag = (raw or "").strip()
    match = VERSION_IN_TAG_RE.match(tag)
    if not match:
        raise ReleaseError(
            "TAG_NAME 非法：{0!r}。需要 x.y.0，或仓库实际 Tag 名如 TAG_V1.6.0".format(
                raw
            )
        )
    patch = match.group(3)
    if patch != "0":
        raise ReleaseError(
            "版本号第三位必须是 0，当前是 {0}（Jenkins 约束）".format(patch)
        )
    return tag


def validate_master_check(value: str) -> str:
    """MASTER_CHECK 是/否（仅 pipeline=release 时用到）。"""
    text = (value or "").strip()
    if text in ("是", "否"):
        return text
    aliases = {"yes": "是", "true": "是", "1": "是", "no": "否", "false": "否", "0": "否"}
    mapped = aliases.get(text.lower())
    if mapped:
        return mapped
    raise ReleaseError("MASTER_CHECK 只能是 是/否，当前是 {0!r}".format(value))


def extract_choices(param: Dict[str, Any]) -> List[str]:
    """兼容 Jenkins choices 的 list / 嵌套 dict。"""
    choices = param.get("choices") or []
    if isinstance(choices, dict):
        inner = choices.get("choices") or choices.get("values") or []
        return [str(x) for x in inner]
    return [str(x) for x in choices]


def find_param(defs: List[Dict[str, Any]], name: str) -> Optional[Dict[str, Any]]:
    """按参数名查找。"""
    for item in defs:
        if item.get("name") == name:
            return item
    return None


def catalog_path() -> Path:
    """本 skill 的 config/libraries.json。"""
    return Path(__file__).resolve().parent.parent / "config" / "libraries.json"


def load_catalog(path: Optional[Path] = None) -> Dict[str, Any]:
    """读库名与 gitlab_path。"""
    target = path or catalog_path()
    if not target.is_file():
        return {"libraries": []}
    return json.loads(target.read_text(encoding="utf-8"))


def catalog_names(catalog: Optional[Dict[str, Any]] = None) -> List[str]:
    """官方库名。"""
    data = catalog if catalog is not None else load_catalog()
    return [str(item["name"]) for item in data.get("libraries") or []]


def alias_map(catalog: Optional[Dict[str, Any]] = None) -> Dict[str, str]:
    """别名表，小写 key。"""
    data = catalog if catalog is not None else load_catalog()
    mapping: Dict[str, str] = {}
    for item in data.get("libraries") or []:
        name = str(item["name"])
        mapping[name.lower()] = name
        for alias in item.get("aliases") or []:
            mapping[str(alias).lower()] = name
    return mapping


def resolve_registry(
    value: str,
    choices: Optional[List[str]] = None,
    catalog: Optional[Dict[str, Any]] = None,
) -> str:
    """用户库名 → REGISTRY_SELECT。"""
    raw = (value or "").strip()
    data = catalog if catalog is not None else load_catalog()
    names = catalog_names(data)
    allowed = list(choices) if choices else list(names)
    if not allowed:
        return raw
    if raw in allowed:
        return raw
    mapped = alias_map(data).get(raw.lower())
    if mapped and mapped in allowed:
        return mapped
    lowered = {c.lower(): c for c in allowed}
    if raw.lower() in lowered:
        return lowered[raw.lower()]
    raise ReleaseError(
        "REGISTRY_SELECT 不在任务选项中：{0!r}。可选：{1}".format(
            value, ", ".join(allowed)
        )
    )


def find_library(name: str, catalog: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
    """官方名对应的库配置。"""
    data = catalog if catalog is not None else load_catalog()
    for item in data.get("libraries") or []:
        if str(item.get("name")) == name:
            return item
    return None


def compose_params(
    pipeline: str,
    *,
    registry: str,
    tag: Optional[str] = None,
    branch: Optional[str] = None,
    master_check: str = "是",
    remark: str = "无",
    catalog: Optional[Dict[str, Any]] = None,
    choices: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """组装 Jenkins 参数；不访问网络。debug 允许 release_mapped=false 的库。"""
    kind = (pipeline or "release").strip().lower()
    if kind not in ("release", "debug"):
        raise ReleaseError("pipeline 只能是 release 或 debug")
    data = catalog if catalog is not None else load_catalog()
    allowed = list(choices) if choices else catalog_names(data)
    registry = resolve_registry(registry, allowed, data)
    lib = find_library(registry, data) or {}
    gitlab_path = str(lib.get("gitlab_path") or "")
    warnings: List[str] = []
    if kind == "release" and lib.get("release_mapped") is False:
        raise ReleaseError(
            "{0} 在下拉里，但 ycmath_har_release.jenkinsfile 的 getHarmonyGitlabProjectPath "
            "没有对应 case，正式包会在「拉取代码」失败。请走 debug 任务，或先补 Jenkinsfile 映射 "
            "（Git：{1}）".format(registry, gitlab_path or "未知")
        )
    if not gitlab_path:
        warnings.append("libraries.json 缺少 gitlab_path，clone 可能失败")
    remark = remark or "无"
    if kind == "release":
        if not tag:
            raise ReleaseError("正式包需要 --tag（Jenkins TAG_NAME，对应仓库 Tag）")
        tag = validate_tag(tag)
        master_check = validate_master_check(master_check)
        params = {
            "REGISTRY_SELECT": registry,
            "TAG_NAME": tag,
            "MASTER_CHECK": master_check,
            "REMARK": remark,
        }
    else:
        branch = (branch or "").strip()
        if not branch:
            raise ReleaseError("调试包需要 --branch（Jenkins BRANCH_NAME）")
        params = {
            "REGISTRY_SELECT": registry,
            "BRANCH_NAME": branch,
            "REMARK": remark,
        }
    return {
        "pipeline": kind,
        "params": params,
        "gitlab_path": gitlab_path,
        "gitlab_url": "https://gitlab.yc345.tv/{0}.git".format(gitlab_path)
        if gitlab_path
        else "",
        "warnings": warnings,
        "actions": ["buildWithParameters"],
    }


def apply_job(client: JenkinsClient, config: Dict[str, str], pipeline: str) -> None:
    """本入口默认切到 har-debug。"""
    if pipeline == "debug":
        client.job = config.get("debug_job") or "har-debug"
    else:
        client.job = config.get("job") or "har-release"


def build_plan(
    client: JenkinsClient,
    config: Dict[str, str],
    *,
    pipeline: str,
    registry: str,
    tag: Optional[str] = None,
    branch: Optional[str] = None,
    master_check: str = "是",
    remark: str = "无",
) -> Dict[str, Any]:
    """带 Jenkins 选项的 compose。"""
    apply_job(client, config, pipeline)
    catalog = load_catalog()
    jenkins_choices: List[str] = []
    try:
        defs = client.parameter_definitions()
        select = find_param(defs, "REGISTRY_SELECT")
        jenkins_choices = extract_choices(select or {})
    except JenkinsError:
        pass
    plan = compose_params(
        pipeline,
        registry=registry,
        tag=tag,
        branch=branch,
        master_check=master_check,
        remark=remark,
        catalog=catalog,
        choices=jenkins_choices or None,
    )
    plan["job"] = client.job
    plan["job_url"] = client.job_url() + "/"
    plan["registry_choices"] = jenkins_choices or catalog_names(catalog)
    return plan


def list_libraries(client: Optional[JenkinsClient] = None) -> Dict[str, Any]:
    """列出 REGISTRY_SELECT。"""
    catalog = load_catalog()
    local = catalog_names(catalog)
    jenkins_choices: List[str] = []
    parameters: List[str] = []
    job = ""
    job_url = ""
    if client is not None:
        defs = client.parameter_definitions()
        select = find_param(defs, "REGISTRY_SELECT")
        jenkins_choices = extract_choices(select or {})
        parameters = [str(item.get("name")) for item in defs]
        job = client.job
        job_url = client.job_url() + "/"
    return {
        "job": job,
        "job_url": job_url,
        "choices": jenkins_choices or local,
        "catalog": local,
        "parameters": parameters,
    }


def format_plan(plan: Dict[str, Any], mode: str) -> str:
    """打印工作分支、来源 commit、升版前后号。"""
    params = plan["params"]
    kind = plan.get("pipeline") or "release"
    lines = [
        "har-{0} [{1}]".format(kind, mode),
        "  registry: {0}".format(params.get("REGISTRY_SELECT")),
        "  gitlab: {0}".format(plan.get("gitlab_url") or plan.get("gitlab_path") or ""),
    ]
    if kind == "debug":
        lines.append("  branch: {0}".format(params.get("BRANCH_NAME")))
        if plan.get("latest_branch"):
            lines.append("  latest_branch: {0}".format(plan["latest_branch"]))
        if plan.get("short_id"):
            lines.append("  latest_commit: {0}".format(plan["short_id"]))
        if plan.get("old_version") and plan.get("new_version"):
            lines.append(
                "  version: {0} -> {1}".format(plan["old_version"], plan["new_version"])
            )
        if plan.get("files"):
            lines.append("  files: {0}".format(", ".join(plan["files"])))
    else:
        lines.append("  tag: {0}".format(params.get("TAG_NAME")))
        lines.append("  master_check: {0}".format(params.get("MASTER_CHECK")))
    lines.extend(
        [
            "  remark: {0}".format(params.get("REMARK")),
            "  job_url: {0}".format(plan.get("job_url")),
        ]
    )
    for warning in plan.get("warnings") or []:
        lines.append("  warning: {0}".format(warning))
    if mode == "execute" and plan.get("queue_url"):
        lines.append("已执行：queue={0}".format(plan["queue_url"]))
    return "\n".join(lines)


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    """CLI。省略 --branch 等同 --auto。"""
    parser = argparse.ArgumentParser(description="触发 Jenkins har-debug")
    parser.add_argument(
        "--pipeline",
        choices=("release", "debug"),
        default="debug",
        help="release=har-release（Tag）；debug=har-debug（分支）；本入口默认 debug",
    )
    parser.add_argument("--registry", help="REGISTRY_SELECT，例如 NetWork")
    parser.add_argument("--tag", help="正式包 TAG_NAME，对应仓库 Tag，第三位须为 0")
    parser.add_argument("--branch", help="调试包 BRANCH_NAME；省略则取最新 commit 所在分支并升版")
    parser.add_argument(
        "--auto",
        action="store_true",
        help="省略分支：最新 commit → 升版 README/CHANGELOG/oh-package.json5 → 再打包",
    )
    parser.add_argument("--master-check", default="是", help="正式包：是/否，默认是")
    parser.add_argument("--remark", default="无", help="飞书备注字段（卡片未必展示）")
    parser.add_argument("--list-libraries", action="store_true")
    parser.add_argument("--status", action="store_true")
    parser.add_argument("--build", type=int, help="构建号，配合 --status")
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--json", action="store_true")
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    """指定分支只触发 Jenkins；省略分支则先 GitLab 升版再打包。"""
    args = parse_args(argv)
    try:
        config = load_jenkins_config()
        client = JenkinsClient(config)
        apply_job(client, config, args.pipeline)
        if args.list_libraries:
            try:
                payload = list_libraries(client)
            except JenkinsError:
                payload = list_libraries(None)
            if args.json:
                print(json.dumps(payload, ensure_ascii=False, indent=2))
            else:
                if payload.get("job_url"):
                    print("job_url: {0}".format(payload["job_url"]))
                    print("parameters: {0}".format(", ".join(payload["parameters"])))
                else:
                    print("source: config/libraries.json")
                print("REGISTRY_SELECT:")
                catalog = load_catalog()
                for name in payload["choices"]:
                    lib = find_library(name, catalog) or {}
                    mapped = "release+debug" if lib.get("release_mapped", True) else "debug-only"
                    print(
                        "  - {0}  {1}  [{2}]".format(
                            name, lib.get("gitlab_path") or "", mapped
                        )
                    )
            return 0
        if args.status:
            if args.build is None:
                raise ReleaseError("--status 需要 --build N")
            info = client.build_info(args.build)
            if args.json:
                print(json.dumps(info, ensure_ascii=False, indent=2))
            else:
                print(
                    "build {0} result={1} building={2} url={3}".format(
                        info.get("number"),
                        info.get("result"),
                        info.get("building"),
                        info.get("url"),
                    )
                )
            return 0
        if not args.registry:
            raise ReleaseError("需要 --registry")
        branch = args.branch
        bump_plan: Optional[Dict[str, Any]] = None
        auto = bool(args.auto) or (
            args.pipeline == "debug" and not (branch or "").strip()
        )
        # 省略分支：最新 commit → 升版（主干走 feat/har-debug）→ Jenkins
        if args.pipeline == "debug" and auto:
            if (args.branch or "").strip():
                raise ReleaseError("--branch 与 --auto 不能同时使用")
            catalog = load_catalog()
            registry = resolve_registry(args.registry, catalog=catalog)
            lib = find_library(registry, catalog) or {}
            gitlab_path = str(lib.get("gitlab_path") or "")
            if not gitlab_path:
                raise ReleaseError("libraries.json 缺少 gitlab_path，无法取最新 commit")
            gl_client = GitLabClient.from_config()
            bump_plan = plan_version_bump(gl_client, gitlab_path)
            branch = bump_plan["work_branch"]
            if args.execute:
                apply_version_bump(gl_client, gitlab_path, bump_plan)
        plan = compose_params(
            args.pipeline,
            registry=args.registry,
            tag=args.tag,
            branch=branch,
            master_check=args.master_check,
            remark=args.remark,
        )
        if bump_plan:
            plan.update(
                {
                    "latest_branch": bump_plan.get("latest_branch"),
                    "short_id": bump_plan.get("short_id"),
                    "old_version": bump_plan.get("old_version"),
                    "new_version": bump_plan.get("new_version"),
                    "files": bump_plan.get("files"),
                    "commit_id": bump_plan.get("commit_id"),
                }
            )
        plan["job"] = client.job
        plan["job_url"] = client.job_url() + "/"
        mode = "execute" if args.execute else "dry-run"
        if args.execute:
            queue_url = client.trigger_build(plan["params"])
            plan["queue_url"] = queue_url
        if args.json:
            out = dict(plan)
            out["mode"] = mode
            print(json.dumps(out, ensure_ascii=False, indent=2))
        else:
            print(format_plan(plan, mode))
        return 0
    except (ReleaseError, JenkinsError, GitLabError, VersionError) as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
