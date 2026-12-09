#!/usr/bin/env python3
"""将 YCMath iOS 工程中三段式 MARKETING_VERSION 改写到指定版本。

硬性规则：只替换 x.y.z 数字段，后缀（如 -ED、-stage、-EDOnline）必须原样保留。
示例：7.116.0-ED → 7.117.0-ED。1.0 等非三段式占位版本不改动。
"""

import argparse
import re
import sys
from pathlib import Path


DEFAULT_PROJECT_FILE = "YCMath-iOS.xcodeproj/project.pbxproj"
VERSION_LINE_PATTERN = re.compile(
    r'(MARKETING_VERSION\s*=\s*)(?P<quote>"?)(?P<body>[^";]+)(?P=quote)(\s*;)'
)
SEMVER_WITH_OPTIONAL_SUFFIX = re.compile(r"^(\d+\.\d+\.\d+)(?:-(.+))?$")


def rewrite_version(body: str, target: str) -> str:
    """只改三段式正式版本；后缀原样拼回，不可删改。"""
    match = SEMVER_WITH_OPTIONAL_SUFFIX.match(body)
    if not match:
        # 1.0 等占位 / 非标准版本：保持不动
        return body

    suffix = match.group(2)
    return f"{target}-{suffix}" if suffix else target


def bump_content(content: str, target: str) -> str:
    """改写工程配置中全部三段式 MARKETING_VERSION。"""
    changed = 0

    def replace(match: re.Match) -> str:
        nonlocal changed
        prefix = match.group(1)
        body = match.group("body")
        ending = match.group(4)
        rewritten = rewrite_version(body, target)
        if rewritten == body:
            return match.group(0)

        changed += 1
        # 有后缀时必须带引号；无后缀保持原工程无引号风格
        if "-" in rewritten:
            return f'{prefix}"{rewritten}"{ending}'
        return f"{prefix}{rewritten}{ending}"

    updated = VERSION_LINE_PATTERN.sub(replace, content)
    if changed == 0:
        raise RuntimeError("未找到可改写的三段式 MARKETING_VERSION")
    return updated


def parse_args() -> argparse.Namespace:
    """解析命令行参数。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--project-file",
        default=DEFAULT_PROJECT_FILE,
        help=f"工程配置路径，默认 {DEFAULT_PROJECT_FILE}",
    )
    parser.add_argument("--to", required=True, help="目标正式版本，如 7.117.0（不含后缀）")
    return parser.parse_args()


def main() -> int:
    """改写工程文件并写回磁盘。"""
    args = parse_args()
    if not re.fullmatch(r"\d+\.\d+\.\d+", args.to):
        print(f"目标版本非法：{args.to}（只接受 x.y.z，不要带 -ED 等后缀）", file=sys.stderr)
        return 2

    path = Path(args.project_file)
    if not path.is_file():
        print(f"找不到工程配置：{path}", file=sys.stderr)
        return 3

    try:
        updated = bump_content(path.read_text(encoding="utf-8"), args.to)
    except (RuntimeError, ValueError) as error:
        print(str(error), file=sys.stderr)
        return 4

    path.write_text(updated, encoding="utf-8")
    print(args.to)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
