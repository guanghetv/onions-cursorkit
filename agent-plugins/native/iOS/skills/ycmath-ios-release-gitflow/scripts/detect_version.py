#!/usr/bin/env python3
"""从 YCMath iOS 工程配置中识别当前操作版本号。"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import List, Optional


DEFAULT_PROJECT_FILE = "YCMath-iOS.xcodeproj/project.pbxproj"
VERSION_PATTERN = re.compile(
    r'MARKETING_VERSION\s*=\s*"?(\d+\.\d+\.\d+)(?:-[^";]+)?"?\s*;'
)


def read_project(project_file: str, ref: Optional[str]) -> str:
    """读取工作区或指定 Git ref 下的工程配置。"""
    if ref:
        result = subprocess.run(
            ["git", "show", f"{ref}:{project_file}"],
            check=False,
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            raise RuntimeError(f"无法读取 {ref}:{project_file}：{result.stderr.strip()}")
        return result.stdout

    path = Path(project_file)
    if not path.is_file():
        raise RuntimeError(f"找不到工程配置：{path}")
    return path.read_text(encoding="utf-8")


def detect_versions(content: str) -> List[str]:
    """提取并去重三段式 MARKETING_VERSION。"""
    return sorted(set(VERSION_PATTERN.findall(content)))


def next_hotfix(version: str) -> str:
    """将正式版本的 patch 位递增一。"""
    major, minor, patch = (int(part) for part in version.split("."))
    return f"{major}.{minor}.{patch + 1}"


def next_minor(version: str) -> str:
    """将正式版本的 minor 位递增一，并把 patch 归零。"""
    major, minor, _patch = (int(part) for part in version.split("."))
    return f"{major}.{minor + 1}.0"


def parse_args() -> argparse.Namespace:
    """解析命令行参数。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--project-file",
        default=DEFAULT_PROJECT_FILE,
        help=f"工程配置路径，默认 {DEFAULT_PROJECT_FILE}",
    )
    parser.add_argument(
        "--ref",
        help="从指定 Git ref 读取工程配置，如 origin/Releaseing",
    )
    bump = parser.add_mutually_exclusive_group()
    bump.add_argument(
        "--next-hotfix",
        action="store_true",
        help="基于识别结果自动递增 patch 位",
    )
    bump.add_argument(
        "--next-minor",
        action="store_true",
        help="基于识别结果自动递增 minor 位，并将 patch 归零",
    )
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    return parser.parse_args()


def main() -> int:
    """检测唯一版本并按指定格式输出。"""
    args = parse_args()
    try:
        versions = detect_versions(read_project(args.project_file, args.ref))
    except RuntimeError as error:
        print(str(error), file=sys.stderr)
        return 2

    if not versions:
        print("未检测到三段式 MARKETING_VERSION", file=sys.stderr)
        return 3
    if len(versions) != 1:
        print(f"检测到多个候选版本：{', '.join(versions)}", file=sys.stderr)
        return 4

    base_version = versions[0]
    if args.next_hotfix:
        version = next_hotfix(base_version)
    elif args.next_minor:
        version = next_minor(base_version)
    else:
        version = base_version

    if args.json:
        print(
            json.dumps(
                {
                    "version": version,
                    "base_version": base_version,
                    "ref": args.ref or "working-tree",
                },
                ensure_ascii=False,
            )
        )
    else:
        print(version)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
