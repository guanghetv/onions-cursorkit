"""HAR 正式包入口：门禁 →（可选）GitLab 建 Tag → dry-run / 触发 Jenkins har-release。

对应斜杠命令：
  /hm-har-release <库> <Tag>   指定 Tag；没有则从 master/main 创建
  /hm-har-release <库>         取 GitLab 已有最新合法正式 Tag（不新建）
  /hm-har-release 添加一个库 <库> <gitlab url> [Tag]
      写入库表 + Jenkins 映射 + 补 build.config/README/CHANGELOG，再打第一包

默认 dry-run；--execute 才写 GitLab 并 POST buildWithParameters。
本机不执行 hvigorw / ohpm；真正打包在 Jenkinsfile。
鉴权：Jenkins 用 config/jenkins.json；GitLab 用 config/gitlab.json 或环境变量。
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
from library_onboard import (
    OnboardError,
    apply_catalog_update,
    apply_jenkins_mapping,
    parse_gitlab_path,
    plan_catalog_update,
    plan_jenkins_mapping,
)
from release_prepare import (
    apply_ensure_release_tag,
    plan_ensure_release_tag,
    trunk_release_version,
)
from version_bump import VersionError


class ReleaseError(Exception):
    """发版计划或门禁失败。"""


# 允许 1.6.0 / v1.6.0 / TAG_V1.6.0。Jenkins checkout 用原始 Tag 名。
VERSION_IN_TAG_RE = re.compile(
    r"^(?:TAG[_-]?V|v)?(\d+)\.(\d+)\.(\d+)$",
    re.IGNORECASE,
)


def validate_tag(raw: str) -> str:
    """校验正式 Tag 形态。返回原始字符串（Jenkins checkout 用 TAG_V1.9.0 而非 1.9.0）。"""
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


def version_from_tag(tag: str) -> str:
    """从 Tag 抽出写入 oh-package 的 x.y.0。"""
    validated = validate_tag(tag)
    match = VERSION_IN_TAG_RE.match(validated)
    if not match:
        raise ReleaseError("无法从 Tag 解析版本：{0!r}".format(tag))
    return "{0}.{1}.{2}".format(match.group(1), match.group(2), match.group(3))


def pick_latest_release_tag(tag_names: List[str]) -> str:
    """从 GitLab 已按 updated desc 排好的名单里，取第一个合法正式 Tag。"""
    skipped: List[str] = []
    for name in tag_names:
        raw = (name or "").strip()
        if not raw:
            continue
        try:
            return validate_tag(raw)
        except ReleaseError:
            skipped.append(raw)
    if not tag_names:
        raise ReleaseError("GitLab 上没有任何 Tag")
    detail = "；已跳过非法 Tag：{0}".format(", ".join(skipped[:8])) if skipped else ""
    raise ReleaseError(
        "GitLab 没有可用的正式 Tag（需要 x.y.0，或 TAG_V1.6.0 这种）{0}".format(detail)
    )


def resolve_release_tag(
    *,
    tag: Optional[str],
    latest: bool,
    gitlab_path: str,
    gitlab_client: Optional[GitLabClient] = None,
) -> Dict[str, str]:
    """显式 Tag，或拉取仓库最新合法正式 Tag。"""
    explicit = (tag or "").strip()
    if explicit and latest:
        raise ReleaseError("--tag 与 --latest-tag 不能同时使用")
    if explicit:
        return {"tag": validate_tag(explicit), "tag_source": "explicit"}
    if not latest:
        raise ReleaseError("正式包需要 --tag，或加 --latest-tag 使用仓库最新正式 Tag")
    if gitlab_client is None:
        gitlab_client = GitLabClient.from_config()
    names = gitlab_client.list_tag_names(gitlab_path)
    chosen = pick_latest_release_tag(names)
    return {"tag": chosen, "tag_source": "latest"}


def validate_master_check(value: str) -> str:
    """Jenkins MASTER_CHECK 只接受 是/否；英文 yes/no 会映射过去。"""
    text = (value or "").strip()
    if text in ("是", "否"):
        return text
    aliases = {"yes": "是", "true": "是", "1": "是", "no": "否", "false": "否", "0": "否"}
    mapped = aliases.get(text.lower())
    if mapped:
        return mapped
    raise ReleaseError("MASTER_CHECK 只能是 是/否，当前是 {0!r}".format(value))


def extract_choices(param: Dict[str, Any]) -> List[str]:
    """兼容 Jenkins 参数 JSON 里 choices 为 list 或套一层 dict。"""
    choices = param.get("choices") or []
    if isinstance(choices, dict):
        inner = choices.get("choices") or choices.get("values") or []
        return [str(x) for x in inner]
    return [str(x) for x in choices]


def find_param(defs: List[Dict[str, Any]], name: str) -> Optional[Dict[str, Any]]:
    """按参数名找 definition。"""
    for item in defs:
        if item.get("name") == name:
            return item
    return None


def catalog_path() -> Path:
    """libraries.json：库名 → gitlab_path / release_mapped / aliases。"""
    return Path(__file__).resolve().parent.parent / "config" / "libraries.json"


def load_catalog(path: Optional[Path] = None) -> Dict[str, Any]:
    """读库表；文件不存在则空表，后续 resolve 会失败得更清楚。"""
    target = path or catalog_path()
    if not target.is_file():
        return {"libraries": []}
    return json.loads(target.read_text(encoding="utf-8"))


def catalog_names(catalog: Optional[Dict[str, Any]] = None) -> List[str]:
    """官方 REGISTRY_SELECT 名列表。"""
    data = catalog if catalog is not None else load_catalog()
    return [str(item["name"]) for item in data.get("libraries") or []]


def alias_map(catalog: Optional[Dict[str, Any]] = None) -> Dict[str, str]:
    """小写别名 → 官方名。preference 与 preferences 不要映射错。"""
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
    """用户输入 → 下拉官方名：精确匹配 → 别名 → 忽略大小写。"""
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
    """按官方名取 gitlab_path、release_mapped。"""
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
    """组装 Jenkins 参数；不访问网络。release 拒未映射库（ycbridge 等）。"""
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
    tag_source = ""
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
        tag_source = "explicit"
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
        "tag_source": tag_source,
    }


def apply_job(client: JenkinsClient, config: Dict[str, str], pipeline: str) -> None:
    """release 用 har-release，debug 用 har-debug。"""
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
    """带 Jenkins 下拉的 compose（库函数，CLI 主路径主要走 main）。"""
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
    """--list-libraries：Jenkins 下拉优先，失败则只用本地 catalog。"""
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
    """给人看的计划摘要。tag (created) 表示本次会/已新建 Tag。"""
    params = plan["params"]
    kind = plan.get("pipeline") or "release"
    lines = [
        "har-{0} [{1}]".format(kind, mode),
        "  registry: {0}".format(params.get("REGISTRY_SELECT")),
        "  gitlab: {0}".format(plan.get("gitlab_url") or plan.get("gitlab_path") or ""),
    ]
    if kind == "debug":
        lines.append("  branch: {0}".format(params.get("BRANCH_NAME")))
    else:
        tag_line = "  tag: {0}".format(params.get("TAG_NAME"))
        if plan.get("tag_source") == "latest":
            tag_line += "  (latest)"
        elif plan.get("tag_source") == "first":
            tag_line += "  (first)"
        elif plan.get("tag_created"):
            tag_line += "  (created)"
        lines.append(tag_line)
        lines.append("  master_check: {0}".format(params.get("MASTER_CHECK")))
        if plan.get("base_branch"):
            lines.append("  base_branch: {0}".format(plan["base_branch"]))
        if plan.get("old_version") and plan.get("new_version"):
            lines.append(
                "  version: {0} -> {1}".format(plan["old_version"], plan["new_version"])
            )
        if plan.get("files"):
            lines.append("  files: {0}".format(", ".join(plan["files"])))
        if plan.get("onboard"):
            onboard = plan["onboard"]
            lines.append(
                "  onboard_catalog: {0}".format(
                    "write" if onboard.get("catalog_write") else "skip"
                )
            )
            lines.append(
                "  onboard_jenkins: {0}".format(
                    ", ".join(onboard.get("jenkins_files") or []) or "skip"
                )
            )
            if onboard.get("first_tag"):
                lines.append("  first_tag: {0}".format(onboard["first_tag"]))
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
    """CLI。本入口默认 --pipeline release。"""
    parser = argparse.ArgumentParser(description="触发 Jenkins HAR 正式包 / 调试包")
    parser.add_argument(
        "--pipeline",
        choices=("release", "debug"),
        default="release",
        help="release=har-release（Tag）；debug=har-debug（分支）",
    )
    parser.add_argument("--registry", help="REGISTRY_SELECT，例如 NetWork")
    parser.add_argument("--tag", help="正式包 TAG_NAME，对应仓库 Tag，第三位须为 0")
    parser.add_argument(
        "--latest-tag",
        action="store_true",
        help="不指定 Tag：取 GitLab 上最近更新的合法正式 Tag",
    )
    parser.add_argument("--branch", help="调试包 BRANCH_NAME")
    parser.add_argument("--master-check", default="是", help="正式包：是/否，默认是")
    parser.add_argument("--remark", default="无", help="飞书备注字段（卡片未必展示）")
    parser.add_argument("--list-libraries", action="store_true")
    parser.add_argument("--status", action="store_true")
    parser.add_argument("--build", type=int, help="构建号，配合 --status")
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--json", action="store_true")
    parser.add_argument(
        "--onboard",
        action="store_true",
        help="新库接入：libraries.json + Jenkinsfile 映射 + 缺发版文件",
    )
    parser.add_argument("--gitlab-url", help="新库 GitLab clone 地址")
    parser.add_argument("--gitlab-path", help="新库路径，如 harmony/sdk/ycproxyserver")
    parser.add_argument(
        "--alias",
        action="append",
        default=[],
        help="新库别名，可重复。默认带仓库名末段",
    )
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    """0 成功；1 门禁/网络失败。指定 Tag 时先 ensure GitLab Tag，再触发 Jenkins。"""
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
        onboard = bool(args.onboard or args.gitlab_url or args.gitlab_path)
        catalog = load_catalog()
        onboard_info: Dict[str, Any] = {}
        gl_client: Optional[GitLabClient] = None
        if onboard:
            if args.pipeline != "release":
                raise ReleaseError("新库接入只用 har-release（--pipeline release）")
            gitlab_path_in = (args.gitlab_path or "").strip()
            if args.gitlab_url:
                gitlab_path_in = parse_gitlab_path(args.gitlab_url)
            try:
                registry_name = resolve_registry(args.registry, catalog=catalog)
            except ReleaseError:
                registry_name = (args.registry or "").strip()
            if not gitlab_path_in:
                existing = find_library(registry_name, catalog) or {}
                gitlab_path_in = str(existing.get("gitlab_path") or "")
            if not gitlab_path_in:
                raise ReleaseError(
                    "新库接入需要 --gitlab-url 或 --gitlab-path，例如 "
                    "https://gitlab.yc345.tv/harmony/sdk/ycproxyserver.git"
                )
            aliases = list(args.alias) if args.alias else None
            catalog_plan = plan_catalog_update(
                name=registry_name,
                gitlab_path=gitlab_path_in,
                aliases=aliases,
            )
            catalog = {"libraries": catalog_plan["libraries"]}
            if args.execute and catalog_plan.get("will_write"):
                apply_catalog_update(catalog_plan)
            gl_client = GitLabClient.from_config()
            jenkins_plan = plan_jenkins_mapping(
                gl_client, registry_name, gitlab_path_in
            )
            if args.execute:
                apply_jenkins_mapping(gl_client, jenkins_plan)
            onboard_info = {
                "catalog_write": bool(catalog_plan.get("will_write")),
                "jenkins_files": jenkins_plan.get("files") or [],
            }
        tag = args.tag
        tag_source = "explicit" if (tag or "").strip() else ""
        ensure_plan: Optional[Dict[str, Any]] = None
        # 指定 Tag：没有则基于 master/main 升版并创建；已有则直接构建
        if args.pipeline == "release":
            registry = resolve_registry(args.registry, catalog=catalog)
            lib = find_library(registry, catalog) or {}
            gitlab_path = str(lib.get("gitlab_path") or "")
            omit_tag = not (tag or "").strip()
            if omit_tag and onboard and not args.latest_tag:
                gl_client = gl_client or GitLabClient.from_config()
                names = gl_client.list_tag_names(gitlab_path)
                if not names:
                    version = trunk_release_version(gl_client, gitlab_path)
                    tag = validate_tag("TAG_V{0}".format(version))
                    tag_source = "first"
                    onboard_info["first_tag"] = tag
                    ensure_plan = plan_ensure_release_tag(
                        gl_client, gitlab_path, tag, version_from_tag(tag)
                    )
                    if args.execute:
                        apply_ensure_release_tag(gl_client, gitlab_path, ensure_plan)
                else:
                    resolved = resolve_release_tag(
                        tag=None,
                        latest=True,
                        gitlab_path=gitlab_path,
                        gitlab_client=gl_client,
                    )
                    tag = resolved["tag"]
                    tag_source = resolved["tag_source"]
            elif args.latest_tag or omit_tag:
                # 省略 Tag 且非新库第一包：只用已有正式 Tag，绝不自动创建
                resolved = resolve_release_tag(
                    tag=tag if (tag or "").strip() else None,
                    latest=True if omit_tag else args.latest_tag,
                    gitlab_path=gitlab_path,
                )
                tag = resolved["tag"]
                tag_source = resolved["tag_source"]
            else:
                tag = validate_tag(tag)
                tag_source = "explicit"
                if not gitlab_path:
                    raise ReleaseError("libraries.json 缺少 gitlab_path，无法创建 Tag")
                gl_client = gl_client or GitLabClient.from_config()
                ensure_plan = plan_ensure_release_tag(
                    gl_client, gitlab_path, tag, version_from_tag(tag)
                )
                if args.execute:
                    apply_ensure_release_tag(gl_client, gitlab_path, ensure_plan)
        plan = compose_params(
            args.pipeline,
            registry=args.registry,
            tag=tag,
            branch=args.branch,
            master_check=args.master_check,
            remark=args.remark,
            catalog=catalog,
        )
        if tag_source:
            plan["tag_source"] = tag_source
        if tag_source == "first":
            plan["tag_source"] = "first"
        if ensure_plan:
            plan.update(
                {
                    "tag_created": ensure_plan.get("tag_created"),
                    "base_branch": ensure_plan.get("base_branch"),
                    "old_version": ensure_plan.get("old_version"),
                    "new_version": ensure_plan.get("new_version"),
                    "files": ensure_plan.get("files"),
                    "short_id": ensure_plan.get("short_id"),
                }
            )
        if onboard_info:
            plan["onboard"] = onboard_info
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
    except (ReleaseError, JenkinsError, GitLabError, VersionError, OnboardError) as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
