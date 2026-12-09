#!/usr/bin/env python3
"""Podfile 中 :path 本地依赖扫描与改写为版本号。"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import List, Tuple

_PATH_POD_RE = re.compile(
    r"""^\s*(binary_)?pod\s+['\"]([^'\"]+)['\"].*:path\s*=>\s*['\"](.+?)['\"]"""
)


@dataclass
class LocalPodRef:
    name: str
    path: str
    kind: str  # "platform" | "business"
    line_index: int
    raw_line: str
    is_binary_pod: bool


def classify_pod(name: str) -> str:
    """name 含 ``YCPlatform`` → ``platform``，否则 ``business``。"""
    if "YCPlatform" in name:
        return "platform"
    return "business"


def _to_absolute_path(raw_path: str, repo_root: Path) -> str:
    path_obj = Path(raw_path)
    if not path_obj.is_absolute():
        path_obj = repo_root / path_obj
    return str(path_obj.resolve())


def scan_path_pods(content: str, *, repo_root: Path) -> List[LocalPodRef]:
    """扫描未注释的 ``pod`` / ``binary_pod`` + ``:path =>`` 行。

    path 相对 ``repo_root`` 转绝对路径。
    """
    refs: List[LocalPodRef] = []
    root = Path(repo_root)

    for index, line in enumerate(content.split("\n")):
        stripped = line.lstrip()
        if stripped.startswith("#"):
            continue

        match = _PATH_POD_RE.match(line)
        if not match:
            continue

        is_binary = match.group(1) is not None
        name = match.group(2)
        abs_path = _to_absolute_path(match.group(3), root)

        refs.append(
            LocalPodRef(
                name=name,
                path=abs_path,
                kind=classify_pod(name),
                line_index=index,
                raw_line=line,
                is_binary_pod=is_binary,
            )
        )

    return refs


def rewrite_path_to_version(
    content: str, pod_name: str, version: str
) -> Tuple[str, bool]:
    """将含 ``:path`` 的对应 pod 行改为版本依赖。

    返回 ``(new_content, changed)``。尽量保留行尾 ``#`` 注释。
    """
    changed = False
    result_lines: List[str] = []

    for line in content.split("\n"):
        stripped = line.lstrip()
        if stripped.startswith("#"):
            result_lines.append(line)
            continue

        match = _PATH_POD_RE.match(line)
        if not match or match.group(2) != pod_name:
            result_lines.append(line)
            continue

        is_binary = match.group(1) is not None
        keyword = "binary_pod" if is_binary else "pod"
        comment = ""
        hash_pos = line.find("#")
        if hash_pos >= 0:
            comment = " " + line[hash_pos:]
        new_line = "{0} '{1}', '{2}'{3}".format(
            keyword, pod_name, version, comment
        )
        result_lines.append(new_line)
        changed = True

    if not changed:
        return content, False

    return "\n".join(result_lines), True
