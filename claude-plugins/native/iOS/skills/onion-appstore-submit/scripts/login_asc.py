#!/usr/bin/env python3
# 用本机注入的 API 私钥登录 App Store Connect。
#
# 凭据不进仓库：优先 ~/.config/ycmath-ios/appstore-submit.env，
# 其次 skill 目录 config.env（gitignore），或 ONION_APPSTORE_CONFIG。
# 标准输出只保留 asc 自己的登录结果，不打印凭据文件内容。

import os
import shutil
import subprocess
import sys
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = Path.home() / ".config" / "ycmath-ios" / "appstore-submit.env"


def resolve_env_path() -> Path:
    """解析凭据文件路径。环境变量可覆盖默认注入位置。"""
    override = os.environ.get("ONION_APPSTORE_CONFIG", "").strip()
    if override:
        return Path(override).expanduser()
    if DEFAULT_CONFIG.is_file():
        return DEFAULT_CONFIG
    local = SKILL_ROOT / "config.env"
    if local.is_file():
        return local
    sys.exit(
        "缺少凭据文件。请复制 config.example.env 到 "
        f"{DEFAULT_CONFIG}（推荐）或本目录 config.env，并填写后重试。"
    )


def load_env(path: Path) -> dict:
    """读取 KEY=VALUE。忽略空行和注释，脱掉值两侧的引号。"""
    if not path.is_file():
        sys.exit(f"缺少凭据文件: {path}")
    # 组/其他人可读时拒绝加载，避免凭据散落在共享机器上。
    mode = path.stat().st_mode & 0o777
    if mode & 0o077:
        sys.exit(f"凭据文件权限过宽（当前 {oct(mode)}），请 chmod 600: {path}")
    values = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def resolve_private_key(env: dict, env_path: Path) -> Path:
    """解析私钥路径：绝对路径优先，否则相对凭据目录 / skill 根。"""
    raw = (env.get("ASC_PRIVATE_KEY") or "").strip()
    if not raw:
        sys.exit("config 缺少 ASC_PRIVATE_KEY（私钥路径）")
    candidate = Path(raw).expanduser()
    if candidate.is_file():
        return candidate
    for base in (env_path.parent, SKILL_ROOT):
        relative = (base / raw).resolve()
        if relative.is_file():
            return relative
    sys.exit(f"缺少私钥文件: {raw}")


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
    env_path = resolve_env_path()
    env = load_env(env_path)
    private_key = resolve_private_key(env, env_path)
    key_id = env.get("ASC_KEY_ID", "")
    issuer_id = env.get("ASC_ISSUER_ID", "")
    if not key_id or not issuer_id:
        sys.exit(f"{env_path} 缺少 ASC_KEY_ID 或 ASC_ISSUER_ID")
    # 私钥文件名必须对上 Key ID。对不上通常是 Issuer ID 和另一把钥匙配错了。
    if key_id not in private_key.name:
        sys.exit(f"私钥文件名和 ASC_KEY_ID 不一致: {private_key.name}")

    # 权限过宽时 asc 会拒绝读取。这里先收成仅本人可读，避免登录失败还去改别的文件。
    private_key.chmod(0o600)
    env_path.chmod(0o600)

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
        str(private_key),
        "--network",
    ]
    result = subprocess.run(command, check=False)
    if result.returncode != 0:
        sys.exit(result.returncode)


if __name__ == "__main__":
    main()
