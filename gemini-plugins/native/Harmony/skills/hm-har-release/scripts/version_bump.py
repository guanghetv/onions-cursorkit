"""正式包升版纯函数：改写 oh-package.json5 / README.md / CHANGELOG.md。

不访问网络。Jenkins 读的是仓库里的 version，不是 Tag 字符串本身。
同仓兄弟包（如 browser 依赖 @yangcong/bridge）必须与本次 version 一致，否则 CI 会失败。
"""

from __future__ import annotations

import re
from typing import Dict, List, Tuple

VERSION_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")
# 只替换第一次出现的 "version"，避免误改 dependencies 里其它包
OH_OWN_VERSION_RE = re.compile(r'("version"\s*:\s*")(\d+\.\d+\.\d+)(")')
OH_NAME_RE = re.compile(r'"name"\s*:\s*"([^"]+)"')
# 模块 README 约定首行：## 最新版本：1.8.0
README_VERSION_RE = re.compile(r"(##\s*最新版本：)(\d+\.\d+\.\d+)")
BUILD_MODULE_RE = re.compile(r"^BUILD_MODULE\s*=\s*(.+)$", re.MULTILINE)


class VersionError(Exception):
    """版本解析或改写失败。"""


def parse_semver(raw: str) -> Tuple[int, int, int]:
    """解析 x.y.z。正式包第三位必须是 0，由调用方（validate_tag）再约束。"""
    match = VERSION_RE.match((raw or "").strip())
    if not match:
        raise VersionError("非法版本号：{0!r}，需要 x.y.z".format(raw))
    return int(match.group(1)), int(match.group(2)), int(match.group(3))


def parse_build_modules(build_config: str) -> List[str]:
    """解析根目录 build.config 的 BUILD_MODULE=bridge,browser。"""
    match = BUILD_MODULE_RE.search(build_config or "")
    if not match:
        return []
    parts = [item.strip() for item in match.group(1).split(",")]
    return [item for item in parts if item]


def extract_oh_name(text: str) -> str:
    """取 oh-package.json5 的 name，例如 @yangcong/bridge。"""
    match = OH_NAME_RE.search(text or "")
    return match.group(1) if match else ""


def extract_oh_version(text: str) -> str:
    """取模块自身 version 字段。"""
    match = OH_OWN_VERSION_RE.search(text or "")
    if not match:
        raise VersionError("oh-package.json5 没有 version")
    return match.group(2)


def replace_own_version(text: str, new_version: str) -> str:
    """只改第一处 version，对应包自身，不扫整文件所有数字。"""
    updated, count = OH_OWN_VERSION_RE.subn(
        lambda m: m.group(1) + new_version + m.group(3),
        text,
        count=1,
    )
    if count != 1:
        raise VersionError("未能改写 oh-package.json5 的 version")
    return updated


def replace_dep_version(text: str, package_name: str, new_version: str) -> str:
    """把 dependencies 里指定包名的版本改成 new_version。"""
    pattern = re.compile(
        r'("{0}"\s*:\s*")(\d+\.\d+\.\d+)(")'.format(re.escape(package_name))
    )
    return pattern.sub(lambda m: m.group(1) + new_version + m.group(3), text)


def bump_oh_package(text: str, new_version: str, sibling_names: List[str]) -> str:
    """自身 version + 同仓 sibling 依赖一并改到目标正式号。"""
    updated = replace_own_version(text, new_version)
    for name in sibling_names:
        updated = replace_dep_version(updated, name, new_version)
    return updated


def default_module_readme(title: str, version: str, package_name: str) -> str:
    """新库缺模块 README 时的最小模板；必须含「## 最新版本：」供后续升版。"""
    name = package_name or title
    return (
        "# {0}\n\n"
        "## 最新版本：{1}\n\n"
        "## 集成方式：\n\n"
        "添加以下依赖：\n"
        "```\n"
        "{2}\n"
        "```\n"
    ).format(title, version, name)


def default_build_config(modules: List[str]) -> str:
    """新库缺根目录 build.config 时写入 BUILD_MODULE。"""
    joined = ",".join(modules)
    return (
        "# 打包前需要注意的文件：\n"
        "# 每个module中【CHANGELOG.md】中的版本说明记得修改，其它地方的版本号，jenkins会自动添加的\n"
        "\n"
        "# 要打包的module名字\n"
        "BUILD_MODULE={0}\n"
    ).format(joined)


def bump_readme(text: str, new_version: str) -> str:
    """没有「最新版本」行则原样返回（例如仓库根 README）。"""
    if not README_VERSION_RE.search(text or ""):
        return text
    return README_VERSION_RE.sub(r"\g<1>" + new_version, text, count=1)


def bump_changelog(text: str, new_version: str, note: str = "正式包") -> str:
    """在「## 更新日志：」后插入 ### x.y.0；已有该标题则不重复。"""
    heading = "### {0}\n{1}\n\n".format(new_version, note)
    body = text or ""
    marker = "### {0}".format(new_version)
    if marker in body:
        return body
    label = "## 更新日志："
    idx = body.find(label)
    if idx >= 0:
        insert_at = idx + len(label)
        rest = body[insert_at:].lstrip("\n")
        return body[:insert_at] + "\n\n" + heading + rest
    return heading + body


def collect_module_actions(
    *,
    modules: List[str],
    files: Dict[str, str],
    new_version: str,
    sibling_names: List[str],
    changelog_note: str = "正式包",
) -> List[Dict[str, str]]:
    """为每个 BUILD_MODULE 生成 GitLab commit actions（尚未过滤未改文件）。"""
    actions: List[Dict[str, str]] = []
    for module in modules:
        oh_path = "{0}/oh-package.json5".format(module)
        if oh_path not in files:
            raise VersionError("缺少 {0}".format(oh_path))
        oh_text = bump_oh_package(files[oh_path], new_version, sibling_names)
        actions.append({"action": "update", "file_path": oh_path, "content": oh_text})
        readme_path = "{0}/README.md".format(module)
        if readme_path in files:
            actions.append(
                {
                    "action": "update",
                    "file_path": readme_path,
                    "content": bump_readme(files[readme_path], new_version),
                }
            )
        else:
            oh_name = extract_oh_name(files[oh_path]) or module
            actions.append(
                {
                    "action": "create",
                    "file_path": readme_path,
                    "content": default_module_readme(module, new_version, oh_name),
                }
            )
        changelog_path = "{0}/CHANGELOG.md".format(module)
        if changelog_path in files:
            actions.append(
                {
                    "action": "update",
                    "file_path": changelog_path,
                    "content": bump_changelog(
                        files[changelog_path], new_version, changelog_note
                    ),
                }
            )
        else:
            actions.append(
                {
                    "action": "create",
                    "file_path": changelog_path,
                    "content": "## 更新日志：\n\n{0}".format(
                        bump_changelog("", new_version, changelog_note)
                    ),
                }
            )
    root_readme = "README.md"
    if root_readme in files and README_VERSION_RE.search(files[root_readme]):
        actions.append(
            {
                "action": "update",
                "file_path": root_readme,
                "content": bump_readme(files[root_readme], new_version),
            }
        )
    return actions


def filter_changed_actions(
    files: Dict[str, str], actions: List[Dict[str, str]]
) -> List[Dict[str, str]]:
    """丢掉内容未变的 update，避免空 commit。create 一律保留。"""
    changed: List[Dict[str, str]] = []
    for item in actions:
        path = item["file_path"]
        if item.get("action") == "create":
            changed.append(item)
            continue
        if files.get(path) != item.get("content"):
            changed.append(item)
    return changed


def current_version_from_modules(files: Dict[str, str], modules: List[str]) -> str:
    """各模块 version 必须相同，与 Jenkins 正式包门禁一致。"""
    versions = []
    for module in modules:
        oh_path = "{0}/oh-package.json5".format(module)
        versions.append(extract_oh_version(files[oh_path]))
    if not versions:
        raise VersionError("没有模块 version")
    if len(set(versions)) != 1:
        raise VersionError("各模块 version 不一致：{0}".format(", ".join(versions)))
    return versions[0]
