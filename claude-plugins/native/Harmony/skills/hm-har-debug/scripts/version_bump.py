"""调试包升版纯函数：改写 oh-package.json5 / README.md / CHANGELOG.md。

Jenkins har-debug 要求 version 第三位不能是 0，因此对正式号做 patch+1。
不要把调试号提交到 master/main（由 working_branch_for 改到 feat/har-debug）。
"""

from __future__ import annotations

import re
from typing import Dict, List, Tuple

VERSION_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")
OH_OWN_VERSION_RE = re.compile(r'("version"\s*:\s*")(\d+\.\d+\.\d+)(")')
OH_NAME_RE = re.compile(r'"name"\s*:\s*"([^"]+)"')
README_VERSION_RE = re.compile(r"(##\s*最新版本：)(\d+\.\d+\.\d+)")
BUILD_MODULE_RE = re.compile(r"^BUILD_MODULE\s*=\s*(.+)$", re.MULTILINE)


class VersionError(Exception):
    """版本解析或改写失败。"""


def parse_semver(raw: str) -> Tuple[int, int, int]:
    """解析 x.y.z。"""
    match = VERSION_RE.match((raw or "").strip())
    if not match:
        raise VersionError("非法版本号：{0!r}，需要 x.y.z".format(raw))
    return int(match.group(1)), int(match.group(2)), int(match.group(3))


def bump_debug_patch(version: str) -> str:
    """第三位 +1。1.8.0 → 1.8.1；已是调试号 1.7.2 → 1.7.3。"""
    """第三位 +1。正式号 1.8.0 → 1.8.1；已是调试号 1.7.2 → 1.7.3。"""
    major, minor, patch = parse_semver(version)
    return "{0}.{1}.{2}".format(major, minor, patch + 1)


def parse_build_modules(build_config: str) -> List[str]:
    """解析 BUILD_MODULE=bridge,browser。"""
    match = BUILD_MODULE_RE.search(build_config or "")
    if not match:
        return []
    parts = [item.strip() for item in match.group(1).split(",")]
    return [item for item in parts if item]


def extract_oh_name(text: str) -> str:
    """取包名，例如 @yangcong/bridge。"""
    match = OH_NAME_RE.search(text or "")
    return match.group(1) if match else ""


def extract_oh_version(text: str) -> str:
    """取模块自身 version。"""
    match = OH_OWN_VERSION_RE.search(text or "")
    if not match:
        raise VersionError("oh-package.json5 没有 version")
    return match.group(2)


def replace_own_version(text: str, new_version: str) -> str:
    """只改第一处 version。"""
    updated, count = OH_OWN_VERSION_RE.subn(
        lambda m: m.group(1) + new_version + m.group(3),
        text,
        count=1,
    )
    if count != 1:
        raise VersionError("未能改写 oh-package.json5 的 version")
    return updated


def replace_dep_version(text: str, package_name: str, new_version: str) -> str:
    """改 dependencies 里指定包的版本。"""
    pattern = re.compile(
        r'("{0}"\s*:\s*")(\d+\.\d+\.\d+)(")'.format(re.escape(package_name))
    )
    return pattern.sub(lambda m: m.group(1) + new_version + m.group(3), text)


def bump_oh_package(text: str, new_version: str, sibling_names: List[str]) -> str:
    """自身 version + 同仓依赖一并升到调试号。"""
    updated = replace_own_version(text, new_version)
    for name in sibling_names:
        updated = replace_dep_version(updated, name, new_version)
    return updated


def bump_readme(text: str, new_version: str) -> str:
    """改「## 最新版本：」；没有该行则不动。"""
    if not README_VERSION_RE.search(text or ""):
        return text
    return README_VERSION_RE.sub(r"\g<1>" + new_version, text, count=1)


def bump_changelog(text: str, new_version: str, note: str = "调试包自动升版") -> str:
    """在更新日志顶部插入 ### x.y.z；已有则跳过。"""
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
    changelog_note: str = "调试包自动升版",
) -> List[Dict[str, str]]:
    """生成 GitLab commit actions。缺 CHANGELOG 则 create。"""
    """files key 为仓库相对路径。返回 GitLab commit actions（update）。"""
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


def working_branch_for(latest_branch: str, auto_branch: str = "feat/har-debug") -> str:
    """主干上禁止提交调试号，改到 feat/har-debug；功能分支则原地升版。"""
    name = (latest_branch or "").strip()
    if name.lower() in ("master", "main"):
        return auto_branch
    return name


def current_version_from_modules(files: Dict[str, str], modules: List[str]) -> str:
    """各模块 version 必须相同。"""
    versions = []
    for module in modules:
        oh_path = "{0}/oh-package.json5".format(module)
        versions.append(extract_oh_version(files[oh_path]))
    if not versions:
        raise VersionError("没有模块 version")
    if len(set(versions)) != 1:
        raise VersionError("各模块 version 不一致：{0}".format(", ".join(versions)))
    return versions[0]
