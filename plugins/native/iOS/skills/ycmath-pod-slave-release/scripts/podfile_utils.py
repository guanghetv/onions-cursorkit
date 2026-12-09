#!/usr/bin/env python3
"""主工程 Podfile 中 pod / binary_pod 版本行解析与替换。"""

from __future__ import annotations

import re
from typing import Tuple

_VERSION_RE = re.compile(r"'([^']*)'")


def update_podfile_version(content: str, pod_name: str, tag: str) -> Tuple[str, str]:
    """更新 Podfile 中指定 pod 的版本串。

    匹配：行含 ``pod`` / ``binary_pod`` 且含 ``'PodName'``；
    替换逗号后第一个 ``'...'`` 版本串。

    返回 ``(new_content, status)``，``status`` 为 ``updated|unchanged|missing``。
    """
    needle = "'{0}'".format(pod_name)
    found = False
    changed = False
    result_lines = []

    for line in content.split("\n"):
        if needle not in line or "pod" not in line:
            result_lines.append(line)
            continue

        found = True
        name_pos = line.find(needle)
        comma_pos = line.find(",", name_pos + len(needle))
        if comma_pos < 0:
            result_lines.append(line)
            continue

        match = _VERSION_RE.search(line, comma_pos)
        if not match:
            result_lines.append(line)
            continue

        old_version = match.group(1)
        if old_version == tag:
            result_lines.append(line)
            continue

        new_line = (
            line[: match.start()] + "'{0}'".format(tag) + line[match.end() :]
        )
        result_lines.append(new_line)
        changed = True

    if not found:
        return content, "missing"

    if not changed:
        return content, "unchanged"

    return "\n".join(result_lines), "updated"
