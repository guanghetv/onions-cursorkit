#!/usr/bin/env python3
"""CocoaPods podspec 版本行解析与替换。"""

import re
from typing import Tuple

_VERSION_ASSIGN = re.compile(
    r"""^\s*(?:s|spec)\.version\s*=\s*["']([^"']+)["']"""
)


def read_podspec_version(content: str) -> str:
    """读取 ``s.version`` / ``spec.version`` 赋值；找不到则抛 ValueError。"""
    for line in content.splitlines():
        match = _VERSION_ASSIGN.match(line)
        if match:
            return match.group(1)
    raise ValueError("podspec 中未找到 s.version / spec.version 行")


def bump_podspec_version(content: str, tag: str) -> Tuple[str, bool]:
    """若 version 已等于 tag 返回 (原内容, True)；否则替换并返回 (新内容, False)。"""
    found = False
    raw_lines = content.split("\n")
    result_lines = []
    for line in raw_lines:
        stripped = line.strip()
        if stripped.startswith("s.version") or stripped.startswith("spec.version"):
            found = True
            if tag in stripped:
                return content, True
            eq = line.find("=")
            if eq < 0:
                raise ValueError("version 行缺少 =")
            result_lines.append(line[: eq + 1] + ' "' + tag + '"')
        else:
            result_lines.append(line)
    if not found:
        raise ValueError("podspec 中未找到 s.version / spec.version 行")
    return "\n".join(result_lines) + ("\n" if content.endswith("\n") else ""), False
