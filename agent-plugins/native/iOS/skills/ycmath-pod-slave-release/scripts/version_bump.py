#!/usr/bin/env python3
"""Autopublish 业务四段号与中台 patch/minor 版本计算。"""

from __future__ import annotations

import re
from typing import List, Optional, Tuple

# 与 ycmath-ios-release-gitflow/scripts/detect_version.py 同 regex
VERSION_PATTERN = re.compile(
    r'MARKETING_VERSION\s*=\s*"?(\d+\.\d+\.\d+)(?:-[^";]+)?"?\s*;'
)

_SEMVER3 = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")
_FOUR_SEGMENT = re.compile(r"^(\d+\.\d+\.\d+)\.(\d+)$")
_HOST_VERSION_TAG = re.compile(r"^7\.\d+\.0\.\d+$")

_MINOR_PATH_MARKERS = ("Public", "Protocol", "API")


def detect_host_marketing_version(pbxproj_content: str) -> str:
    """提取唯一三段式 MARKETING_VERSION；0 个或多个候选均抛 ValueError。"""
    versions = sorted(set(VERSION_PATTERN.findall(pbxproj_content)))
    if not versions:
        raise ValueError("未检测到三段式 MARKETING_VERSION")
    if len(versions) > 1:
        raise ValueError(f"检测到多个候选版本：{', '.join(versions)}")
    return versions[0]


def next_business_version(host_version: str, existing_tags: List[str]) -> str:
    """业务库四段号：前缀 H. 下取最大第四段 N，返回 H.(N+1)；无则 H.1。"""
    prefix = f"{host_version}."
    max_n = 0
    found = False
    for tag in existing_tags:
        if not tag.startswith(prefix):
            continue
        match = _FOUR_SEGMENT.match(tag)
        if not match or match.group(1) != host_version:
            continue
        found = True
        max_n = max(max_n, int(match.group(2)))
    if not found:
        return f"{host_version}.1"
    return f"{host_version}.{max_n + 1}"


def uses_host_version_scheme(existing_tags: List[str]) -> bool:
    """历史 Tag 是否稳定采用 ``7.x.0.N`` 主工程四段号。

    以可识别 Tag 的多数格式为准，避免一次误发四段号就把长期使用
    semver3 的库永久切换到主工程版本体系。
    """
    host_count = sum(
        1 for tag in existing_tags if _HOST_VERSION_TAG.match(tag.strip())
    )
    semver_count = sum(1 for tag in existing_tags if _SEMVER3.match(tag.strip()))
    if host_count == 0:
        return False
    if semver_count == 0:
        return True
    return host_count > semver_count


def parse_semver3(tag: str) -> Optional[Tuple[int, int, int]]:
    """解析 x.y.z；不合规则返回 None。"""
    match = _SEMVER3.match(tag.strip())
    if not match:
        return None
    return int(match.group(1)), int(match.group(2)), int(match.group(3))


def bump_platform_version(base: str, level: str) -> str:
    """中台库 bump：level 为 patch|minor。"""
    parsed = parse_semver3(base)
    if parsed is None:
        raise ValueError(f"非法 semver3 版本：{base}")
    major, minor, patch = parsed
    if level == "patch":
        return f"{major}.{minor}.{patch + 1}"
    if level == "minor":
        return f"{major}.{minor + 1}.0"
    raise ValueError(f"level 须为 patch|minor，收到：{level}")


def suggest_platform_bump(diff_stat: dict) -> Tuple[str, str]:
    """根据 diff 启发式建议 patch|minor，返回 (level, reason)。"""
    files_changed = int(diff_stat.get("files_changed") or 0)
    insertions = int(diff_stat.get("insertions") or 0)
    deletions = int(diff_stat.get("deletions") or 0)
    paths = list(diff_stat.get("paths") or [])
    churn = insertions + deletions

    if files_changed == 0 and churn == 0 and not paths:
        return "patch", "无增量 diff，强制发版默认 patch"

    path_hit = next(
        (
            p
            for p in paths
            if any(marker in p for marker in _MINOR_PATH_MARKERS)
        ),
        None,
    )
    if files_changed >= 8:
        return "minor", f"改动文件数 {files_changed} >= 8，建议 minor"
    if churn >= 400:
        return "minor", f"增删行合计 {churn} >= 400，建议 minor"
    if path_hit is not None:
        return "minor", f"路径含 Public/Protocol/API（{path_hit}），建议 minor"
    return "patch", f"改动文件 {files_changed}、增删 {churn}，建议 patch"
