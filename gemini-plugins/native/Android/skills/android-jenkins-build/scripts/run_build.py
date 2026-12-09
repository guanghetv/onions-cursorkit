#!/usr/bin/env python3
"""
Jenkins 打包执行脚本
用法: python3 run_build.py <版本号>
示例: python3 run_build.py v7.108.0

说明:
  - 操作的是技能目录内的 jenk_A_Gray.py，原始文件不会被修改
  - 修改技能内脚本的 BRANCH_TAG_NAME 后执行构建
"""
import sys
import re
import subprocess
import os

# 技能内置的打包脚本路径（与本脚本同目录）
SKILL_DIR = os.path.dirname(os.path.abspath(__file__))
BUILD_SCRIPT = os.path.join(SKILL_DIR, "jenk_A_Gray.py")
# 虚拟环境中的 Python 解释器
VENV_PYTHON = os.path.join(SKILL_DIR, "..", ".venv", "bin", "python3")

VERSION_PATTERN = re.compile(r'(BRANCH_TAG_NAME\s*=\s*")[^"]+(")')
# 版本号格式: v数字.数字.数字 或 数字.数字.数字（允许后缀如 _skill）
VERSION_FORMAT = re.compile(r'^v?\d+\.\d+\.\d+\w*$')


def update_and_run(version: str):
    # 自动补全 v 前缀
    if not version.startswith("v"):
        version = "v" + version

    # 校验版本号格式
    if not VERSION_FORMAT.match(version):
        print(f"[错误] 版本号格式不正确: {version}")
        print("正确格式示例: v7.108.0 或 7.108.0")
        sys.exit(1)

    # 读取技能内置打包脚本
    with open(BUILD_SCRIPT, "r", encoding="utf-8") as f:
        content = f.read()

    # 找到当前版本号
    match = VERSION_PATTERN.search(content)
    if not match:
        print(f"[错误] 未找到 BRANCH_TAG_NAME 字段，请检查脚本: {BUILD_SCRIPT}")
        sys.exit(1)

    current_line = match.group(0)
    new_content = VERSION_PATTERN.sub(rf'\g<1>{version}\g<2>', content, count=1)

    print(f"[信息] 修改版本号: {current_line}  ->  BRANCH_TAG_NAME = \"{version}\"")

    # 修改技能内置脚本
    with open(BUILD_SCRIPT, "w", encoding="utf-8") as f:
        f.write(new_content)

    print(f"[信息] 已更新技能内置脚本: {BUILD_SCRIPT}")
    print(f"[信息] 开始执行打包脚本...")
    print("-" * 60)

    # 执行打包脚本（使用虚拟环境的 Python）
    if not os.path.isfile(VENV_PYTHON):
        print(f"[警告] 虚拟环境不存在: {VENV_PYTHON}，将使用系统 Python")
        python_bin = sys.executable
    else:
        python_bin = VENV_PYTHON

    result = subprocess.run(
        [python_bin, BUILD_SCRIPT],
        capture_output=False
    )

    if result.returncode != 0:
        print(f"\n[警告] 脚本退出码: {result.returncode}")
    else:
        print(f"\n[完成] 打包脚本执行成功")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("用法: python3 run_build.py <版本号>")
        print("示例: python3 run_build.py v7.108.0")
        sys.exit(1)

    version_arg = sys.argv[1].strip()
    update_and_run(version_arg)
