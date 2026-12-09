#!/usr/bin/env python3
"""产线配置加载与 pod 名称 / specs project 解析。"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Optional


def default_config_path() -> Path:
    return Path(__file__).resolve().parent.parent / "config" / "lines.json"


def load_lines_config(config_path: Optional[Path] = None) -> Dict[str, Any]:
    path = config_path if config_path is not None else default_config_path()
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def get_line(config: Dict[str, Any], line: str) -> Dict[str, Any]:
    lines = config.get("lines") or {}
    if line not in lines:
        raise ValueError("未知产线: {0}".format(line))
    return lines[line]


def resolve_pod_name(raw_name: str, aliases: dict) -> str:
    return aliases.get(raw_name, raw_name)


def resolve_specs_project_id(
    config: Dict[str, Any], line_cfg: Dict[str, Any], pod_name: str
) -> int:
    if "YCPlatform" in pod_name:
        return int(config.get("platform_specs_project_id", line_cfg["specs_project_id"]))
    return int(line_cfg["specs_project_id"])
