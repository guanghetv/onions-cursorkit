"""新 HAR 库接入：库表、Jenkinsfile 映射、缺发版文件引导。

对应斜杠命令：
  /hm-har-release 添加一个库 <库名> <gitlab url> [Tag]

默认 dry-run。--execute 才写 skill 的 libraries.json、android_ci Jenkinsfile、组件仓缺文件。
"""

from __future__ import annotations

import json
import re
import urllib.parse
from pathlib import Path
from typing import Any, Dict, List, Optional

from gitlab_client import GitLabClient, GitLabError

ANDROID_CI_PATH = "android/android_ci"
ANDROID_CI_BRANCH = "yc_harmony"
RELEASE_JENKINSFILE = "ycmath_har_release.jenkinsfile"
DEBUG_JENKINSFILE = "ycmath_har_debug.jenkinsfile"

SKIP_MODULE_DIRS = {
    "entry",
    "AppScope",
    "hvigor",
    "oh_modules",
    ".hvigor",
    "node_modules",
}

CHOICE_RE = re.compile(
    r"(choice\(name: 'REGISTRY_SELECT', choices: \[)([^\]]+)(\])"
)


class OnboardError(Exception):
    """新库接入计划失败。"""


def skill_root() -> Path:
    """hm-har-release 根目录（不要写死本机绝对路径）。"""
    return Path(__file__).resolve().parent.parent


def catalog_path(root: Optional[Path] = None) -> Path:
    return (root or skill_root()) / "config" / "libraries.json"


def sibling_debug_catalog(root: Optional[Path] = None) -> Path:
    """hm-har-debug 与本 skill 并列；新库两边库表一起改。"""
    return (root or skill_root()).parent / "hm-har-debug" / "config" / "libraries.json"


def parse_gitlab_path(raw: str) -> str:
    """https://gitlab.yc345.tv/harmony/sdk/ycproxyserver.git → harmony/sdk/ycproxyserver"""
    text = (raw or "").strip()
    if not text:
        raise OnboardError("缺少 GitLab 地址")
    if text.endswith(".git"):
        text = text[:-4]
    if text.startswith("git@"):
        _, _, rest = text.partition(":")
        path = rest.strip().strip("/")
        if not path:
            raise OnboardError("无法从 SSH 地址解析项目路径：{0!r}".format(raw))
        return path
    parsed = urllib.parse.urlparse(text)
    if parsed.scheme in ("http", "https") and parsed.path:
        return parsed.path.strip("/")
    if "/" in text and "://" not in text:
        return text.strip("/")
    raise OnboardError("无法解析 GitLab 地址：{0!r}".format(raw))


def default_aliases(name: str, gitlab_path: str) -> List[str]:
    """库名之外补仓库末段，避免 ycproxyserver / proxyserver 对不上。"""
    aliases: List[str] = []
    repo = gitlab_path.strip("/").split("/")[-1]
    if repo and repo.lower() != name.lower():
        aliases.append(repo)
    dashed = name.replace("_", "-")
    if dashed != name:
        aliases.append(dashed)
    return aliases


def upsert_library(
    libraries: List[Dict[str, Any]],
    *,
    name: str,
    gitlab_path: str,
    aliases: Optional[List[str]] = None,
    release_mapped: bool = True,
) -> List[Dict[str, Any]]:
    """按官方名插入或覆盖；插在 demo 前面，和现有表顺序一致。已有库且未传 aliases 则保留原别名。"""
    existing = next((row for row in libraries if str(row.get("name")) == name), None)
    if aliases is None:
        if existing and existing.get("aliases") is not None:
            aliases = list(existing.get("aliases") or [])
        else:
            aliases = default_aliases(name, gitlab_path)
    mapped = release_mapped
    if existing is not None and existing.get("release_mapped") is False and release_mapped is True:
        mapped = False
    item = {
        "name": name,
        "gitlab_path": gitlab_path,
        "release_mapped": mapped,
        "aliases": list(aliases),
    }
    updated = [dict(row) for row in libraries]
    for index, existing in enumerate(updated):
        if str(existing.get("name")) == name:
            updated[index] = item
            return updated
    for index, existing in enumerate(updated):
        if str(existing.get("name")) == "demo":
            updated.insert(index, item)
            return updated
    updated.append(item)
    return updated


def dump_catalog(libraries: List[Dict[str, Any]]) -> str:
    """一行一个库，贴近现有 libraries.json。"""
    lines = ["{", '  "libraries": [']
    for index, item in enumerate(libraries):
        comma = "," if index < len(libraries) - 1 else ""
        lines.append("    " + json.dumps(item, ensure_ascii=False) + comma)
    lines.extend(["  ]", "}", ""])
    return "\n".join(lines)


def load_catalog_file(path: Path) -> List[Dict[str, Any]]:
    if not path.is_file():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    return list(data.get("libraries") or [])


def write_catalog_file(path: Path, libraries: List[Dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(dump_catalog(libraries), encoding="utf-8")


def ensure_registry_choice(text: str, name: str) -> str:
    """往 REGISTRY_SELECT choices 插入库名；已有则不动。"""
    quoted = "'{0}'".format(name)

    def replacer(match: re.Match[str]) -> str:
        inner = match.group(2)
        if quoted in inner:
            return match.group(0)
        if "'demo'" in inner:
            inner = inner.replace("'demo'", "{0},'demo'".format(quoted), 1)
        else:
            inner = inner + "," + quoted
        return match.group(1) + inner + match.group(3)

    updated, count = CHOICE_RE.subn(replacer, text, count=1)
    if count != 1:
        raise OnboardError("Jenkinsfile 找不到 REGISTRY_SELECT choices")
    return updated


def ensure_switch_case(text: str, name: str, gitlab_path: str) -> str:
    """往 getHarmonyGitlabProjectPath 加 case；已有则不动。"""
    needle = "case '{0}':".format(name)
    if needle in text:
        return text
    line = "        case '{0}': return '{1}'\n".format(name, gitlab_path)
    marker = "        default: return null"
    if marker not in text:
        raise OnboardError("Jenkinsfile 找不到 getHarmonyGitlabProjectPath 的 default")
    return text.replace(marker, line + marker, 1)


def patch_jenkinsfile(text: str, name: str, gitlab_path: str) -> str:
    """下拉 + Git 映射一起改。"""
    return ensure_switch_case(ensure_registry_choice(text, name), name, gitlab_path)


def infer_build_modules(
    client: GitLabClient, gitlab_path: str, ref: str
) -> List[str]:
    """根目录下带 oh-package.json5 的文件夹，排除 entry / AppScope。"""
    items = client.list_tree(gitlab_path, ref)
    modules: List[str] = []
    for item in items:
        if item.get("type") != "tree":
            continue
        name = str(item.get("name") or item.get("path") or "").strip("/")
        if not name or name in SKIP_MODULE_DIRS:
            continue
        oh_path = "{0}/oh-package.json5".format(name)
        try:
            client.get_file(gitlab_path, oh_path, ref)
        except GitLabError as exc:
            if exc.status_code == 404:
                continue
            raise
        modules.append(name)
    if not modules:
        raise OnboardError(
            "无法推断 BUILD_MODULE：{0} 根目录没有带 oh-package.json5 的模块".format(
                gitlab_path
            )
        )
    return modules


def plan_catalog_update(
    *,
    name: str,
    gitlab_path: str,
    aliases: Optional[List[str]] = None,
    root: Optional[Path] = None,
) -> Dict[str, Any]:
    """本地 libraries.json 计划（release + 并列 debug）。"""
    release_path = catalog_path(root)
    current = load_catalog_file(release_path)
    names = [str(item.get("name")) for item in current]
    already = name in names
    updated = upsert_library(
        current, name=name, gitlab_path=gitlab_path, aliases=aliases
    )
    will_write = dump_catalog(current) != dump_catalog(updated)
    targets = [str(release_path)]
    debug_path = sibling_debug_catalog(root)
    if debug_path.parent.is_dir():
        targets.append(str(debug_path))
    return {
        "already_in_catalog": already,
        "gitlab_path": gitlab_path,
        "libraries": updated,
        "files": targets,
        "will_write": will_write,
    }


def plan_jenkins_mapping(
    client: GitLabClient, name: str, gitlab_path: str
) -> Dict[str, Any]:
    """android_ci yc_harmony 两份 Jenkinsfile 的 diff 计划。"""
    actions: List[Dict[str, str]] = []
    files: List[str] = []
    for rel in (RELEASE_JENKINSFILE, DEBUG_JENKINSFILE):
        original = client.get_file(ANDROID_CI_PATH, rel, ANDROID_CI_BRANCH)
        patched = patch_jenkinsfile(original, name, gitlab_path)
        if patched != original:
            files.append(rel)
            actions.append(
                {"action": "update", "file_path": rel, "content": patched}
            )
    return {
        "registry": name,
        "gitlab_path": ANDROID_CI_PATH,
        "branch": ANDROID_CI_BRANCH,
        "files": files,
        "actions": actions,
        "will_commit": bool(actions),
    }


def apply_catalog_update(plan: Dict[str, Any], root: Optional[Path] = None) -> None:
    """写入本 skill 与 hm-har-debug 的 libraries.json。"""
    libraries = plan["libraries"]
    write_catalog_file(catalog_path(root), libraries)
    debug_path = sibling_debug_catalog(root)
    if debug_path.parent.is_dir():
        write_catalog_file(debug_path, libraries)


def apply_jenkins_mapping(client: GitLabClient, plan: Dict[str, Any]) -> Dict[str, Any]:
    """提交 android_ci Jenkinsfile。无 diff 则跳过。"""
    if not plan.get("will_commit"):
        return plan
    result = client.commit_actions(
        ANDROID_CI_PATH,
        ANDROID_CI_BRANCH,
        "feat(harmony): 添加 {0} HAR 打包映射".format(
            plan.get("registry") or "library"
        ),
        plan["actions"],
    )
    plan["commit"] = str(result.get("id") or "")
    return plan
