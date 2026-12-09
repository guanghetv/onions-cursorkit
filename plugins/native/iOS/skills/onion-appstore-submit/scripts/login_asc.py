#!/usr/bin/env python3
# 用 skill 目录里的 API 私钥登录 App Store Connect。
#
# 钥匙串不能跟着目录拷贝，同事第一次使用时跑这个脚本。
# 配置和私钥都在 skill 根目录，不依赖某个人家目录下的 ~/.asc/onion.env。
# 标准输出只保留 asc 自己的登录结果，不打印 config.env。

import shutil
import subprocess
import sys
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
ENV_PATH = SKILL_ROOT / "config.env"
# 文件名里的 Key ID 必须和 config.env 的 ASC_KEY_ID 一致，否则 asc 会拒绝这把私钥。
PRIVATE_KEY = SKILL_ROOT / "AuthKey_Y7UT4R9978.p8"


def load_env(path: Path) -> dict:
    """读取 KEY=VALUE。忽略空行和注释，脱掉值两侧的引号。"""
    if not path.is_file():
        sys.exit(f"缺少凭据文件: {path}")
    values = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def find_asc() -> str:
    """优先用官方安装脚本放到 ~/.local/bin 的 asc。

    Intel 版 Homebrew 在 arm64 上会从源码编译，不作为查找路径。
    """
    local = Path.home() / ".local" / "bin" / "asc"
    if local.is_file():
        return str(local)
    found = shutil.which("asc")
    if found:
        return found
    # 没装就停。安装脚本要用户自己在终端执行，避免 Agent 在没确认时去拉 GitHub。
    sys.exit(
        "未安装 asc。在终端执行：\n"
        "curl -fsSL https://asccli.sh/install | bash\n"
        "装好后告诉我，再继续提审。"
    )


def main() -> None:
    if not PRIVATE_KEY.is_file():
        sys.exit(f"缺少私钥: {PRIVATE_KEY.name}")
    env = load_env(ENV_PATH)
    key_id = env.get("ASC_KEY_ID", "")
    issuer_id = env.get("ASC_ISSUER_ID", "")
    if not key_id or not issuer_id:
        sys.exit("config.env 缺少 ASC_KEY_ID 或 ASC_ISSUER_ID")
    # 私钥文件名必须对上 Key ID。对不上通常是 Issuer ID 和另一把钥匙配错了。
    if key_id not in PRIVATE_KEY.name:
        sys.exit(f"私钥文件名和 ASC_KEY_ID 不一致: {PRIVATE_KEY.name}")

    # 权限过宽时 asc 会拒绝读取。这里先收成仅本人可读，避免登录失败还去改别的文件。
    PRIVATE_KEY.chmod(0o600)
    ENV_PATH.chmod(0o600)

    command = [
        find_asc(),
        "auth",
        "login",
        "--name",
        "Onion",
        "--key-id",
        key_id,
        "--issuer-id",
        issuer_id,
        "--private-key",
        str(PRIVATE_KEY),
        "--network",
    ]
    result = subprocess.run(command, check=False)
    if result.returncode != 0:
        sys.exit(result.returncode)


if __name__ == "__main__":
    main()
