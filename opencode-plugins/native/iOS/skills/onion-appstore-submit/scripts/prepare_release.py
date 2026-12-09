#!/usr/bin/env python3
# 提审前的本地准备：在 Jenkins 触发打包，并随机抽一条更新说明。
# Jenkins 成功后会自己把 IPA 传到 App Store Connect，本脚本不下载、不上传。
#
# 约定：
# - 只服务洋葱学园-AI超级进化这一条提审流程，不负责登录 App Store Connect。
# - Jenkins 账号等敏感项从本机注入：~/.config/ycmath-ios/appstore-submit.env、
#   skill 目录 config.env（gitignore），或 ONION_APPSTORE_CONFIG；禁止写入仓库。
# - 本脚本只读凭据里的 Jenkins 项，不读取 .p8。标准输出只有版本、IPA 路径和文案。
# - 用户说「提审 x.y.z」时，先 --trigger-only 触发打包并立刻返回。商店包通常要几十分钟，
#   这期间去 App Store Connect 创建版本，再用 --queue-id 等待。默认分支 Releaseing。
# - 包是否为本次版本，由 App Store Connect 上该营销版本的构建确认，不在本地拆 IPA。

import argparse
import base64
import http.cookiejar
import io
import json
import os
import random
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from html.parser import HTMLParser
from pathlib import Path
from plistlib import load as load_plist

SKILL_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = Path.home() / ".config" / "ycmath-ios" / "appstore-submit.env"
NOTES_PATH = SKILL_ROOT / "references" / "whats-new.json"
DOWNLOAD_DIR = Path.home() / ".asc" / "ipas"
# 商店正式包在 Jenkins 工作区里的固定文件名。版本号在 Info.plist，不在文件名。
IPA_NAME = "YCMath-iOS-Official-Release.ipa"
DEFAULT_BRANCH = "Releaseing"


def resolve_env_path() -> Path:
    """解析凭据文件：环境变量 > ~/.config 注入 > skill 本地 gitignore 文件。"""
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
    """读取 KEY=VALUE 凭据。

    不用 python-dotenv，是为了脚本只依赖标准库，Agent 直接 python3 就能跑。
    忽略空行和注释；值外层的引号脱掉，避免把引号本身送进 Jenkins 认证。
    """
    if not path.is_file():
        sys.exit(f"缺少凭据文件: {path}")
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


class IpaLinkParser(HTMLParser):
    """从 Jenkins 目录页的 <a href> 里收集 .ipa。

    工作区打开后是 HTML 列表，不是 JSON API。只认链接，避免把页面标题或其他文本当成包名。
    """

    def __init__(self):
        super().__init__()
        self.hrefs = []

    def handle_starttag(self, tag, attrs):
        if tag != "a":
            return
        href = dict(attrs).get("href")
        # 查询参数可能挂在文件名后面，先丢掉再判断后缀。
        if href and href.split("?", 1)[0].endswith(".ipa"):
            self.hrefs.append(href)


class JenkinsClient:
    """Jenkins Basic Auth 客户端。

    认证放在请求头里，不写进 URL。这台机器前面的网关遇到用户名写在网址里会回 502。
    触发构建还要带 CSRF crumb，并保留 cookie，否则 crumb 会失效。
    """

    def __init__(self, user: str, password: str):
        self.user = user
        self.password = password
        self.token = base64.b64encode(f"{user}:{password}".encode()).decode()
        self.cookie_jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self.cookie_jar)
        )

    def request(self, url: str, data=None, headers=None, method=None, timeout=120):
        merged = {
            "Authorization": f"Basic {self.token}",
            "User-Agent": "onion-appstore-submit",
        }
        if headers:
            merged.update(headers)
        request = urllib.request.Request(url, data=data, headers=merged, method=method)
        return self.opener.open(request, timeout=timeout)

    def json(self, url: str, timeout=60):
        with self.request(url, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))

    def crumb(self, job_url: str) -> dict:
        """取 CSRF crumb。

        job_url 可能是 view 路径，crumb 接口挂在 Jenkins 根上。
        """
        parsed = urllib.parse.urlsplit(job_url)
        root = f"{parsed.scheme}://{parsed.netloc}"
        data = self.json(f"{root}/crumbIssuer/api/json")
        return {data["crumbRequestField"]: data["crumb"]}


def trigger_build(client: JenkinsClient, job_url: str, branch: str) -> int:
    """用 BRANCH_NAME 触发参数化构建，返回排队号。

    成功时 Jenkins 回 201，Location 指向 queue item。
    """
    base = job_url.rstrip("/")
    crumb = client.crumb(base)
    body = urllib.parse.urlencode({"BRANCH_NAME": branch}).encode()
    headers = {
        **crumb,
        "Content-Type": "application/x-www-form-urlencoded",
    }
    try:
        with client.request(
            f"{base}/buildWithParameters",
            data=body,
            headers=headers,
            method="POST",
            timeout=60,
        ) as response:
            location = response.headers.get("Location") or ""
            status = response.status
    except urllib.error.HTTPError as error:
        # 有的 Jenkins 配置会用 302 指向 queue，也算触发成功。
        if error.code not in (201, 302):
            detail = error.read(300).decode("utf-8", "replace")
            sys.exit(f"触发 Jenkins 失败 HTTP {error.code}: {detail}")
        location = error.headers.get("Location") or ""
        status = error.code

    match = re.search(r"/queue/item/(\d+)/?", location)
    if not match:
        sys.exit(f"触发成功但没有 queue item，HTTP {status} Location={location}")
    return int(match.group(1))


def wait_for_build(client: JenkinsClient, job_url: str, queue_id: int) -> dict:
    """先等出构建号，再等到 building=false。

    商店打包经常要 30–90 分钟。这里最多等 2 小时。超时后停止，不改用旧 IPA。
    """
    parsed = urllib.parse.urlsplit(job_url)
    root = f"{parsed.scheme}://{parsed.netloc}"
    build_number = None
    deadline = time.time() + 2 * 60 * 60
    while time.time() < deadline:
        item = client.json(f"{root}/queue/item/{queue_id}/api/json")
        if item.get("cancelled"):
            sys.exit(f"Jenkins 排队被取消: queue/{queue_id}")
        executable = item.get("executable") or {}
        if executable.get("number") is not None:
            build_number = int(executable["number"])
            break
        why = item.get("why") or "排队中"
        print(f"Jenkins 排队中 queue/{queue_id}: {why}", file=sys.stderr, flush=True)
        time.sleep(10)
    if build_number is None:
        sys.exit(f"等待排队超时: queue/{queue_id}")

    build_api = f"{job_url.rstrip('/')}/{build_number}/api/json"
    while time.time() < deadline:
        build = client.json(build_api)
        if not build.get("building"):
            result = build.get("result")
            if result != "SUCCESS":
                sys.exit(f"Jenkins #{build_number} 失败: {result}")
            return {
                "build_number": build_number,
                "result": result,
                "branch": next(
                    (
                        p.get("value")
                        for p in build.get("actions", [])
                        if isinstance(p, dict)
                        for q in (p.get("parameters") or [])
                        if q.get("name") == "BRANCH_NAME"
                    ),
                    None,
                ),
            }
        print(
            f"Jenkins 打包中 #{build_number}",
            file=sys.stderr,
            flush=True,
        )
        time.sleep(20)
    sys.exit(f"等待打包超时: #{build_number}")


def list_ipas(client: JenkinsClient, base_url: str) -> list:
    """列出 Official-Release 目录下的 IPA 文件名，保持页面出现顺序并去重。"""
    with client.request(base_url, timeout=60) as response:
        body = response.read().decode("utf-8", errors="replace")
    parser = IpaLinkParser()
    parser.feed(body)
    names = []
    for href in parser.hrefs:
        name = urllib.parse.unquote(href.split("?", 1)[0].rstrip("/").split("/")[-1])
        if name.endswith(".ipa") and name not in names:
            names.append(name)
    return names


def download_ipa(client: JenkinsClient, base_url: str, dest: Path) -> None:
    """覆盖下载正式包。

    每次提审都先触发新打包，本地旧文件不能复用，否则会继续传上一版。
    """
    dest.parent.mkdir(parents=True, exist_ok=True)
    ipa_url = base_url + urllib.parse.quote(IPA_NAME)
    with client.request(ipa_url, timeout=300) as response, dest.open("wb") as out:
        while True:
            chunk = response.read(1024 * 1024)
            if not chunk:
                break
            out.write(chunk)
    os.chmod(dest, 0o600)


def read_ipa_version(ipa_path: Path) -> str:
    """从 IPA 里主 App 的 Info.plist 读 CFBundleShortVersionString。

    工作区包名固定，只能靠包内版本号核对用户要提审的 x.y.z。
    """
    with zipfile.ZipFile(ipa_path) as archive:
        candidates = [
            name
            for name in archive.namelist()
            if name.startswith("Payload/")
            and name.endswith(".app/Info.plist")
            and name.count("/") == 2
        ]
        if not candidates:
            sys.exit("IPA 里没有 Payload/*.app/Info.plist")
        # 主 App 的 Info.plist 在 Payload 下第一层；appex/bundle 更深，已经按 count("/")==2 滤掉。
        raw = archive.read(candidates[0])
    info = load_plist(io.BytesIO(raw))
    version = str(info.get("CFBundleShortVersionString") or "").strip()
    if not version:
        sys.exit("IPA Info.plist 缺少 CFBundleShortVersionString")
    return version


def main() -> None:
    """触发 Jenkins 打包，校验 IPA 版本，并输出本次提审要用的文案。"""
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", required=True)
    parser.add_argument(
        "--branch",
        default=DEFAULT_BRANCH,
        help="Jenkins BRANCH_NAME，默认 Releaseing",
    )
    parser.add_argument(
        "--trigger-only",
        action="store_true",
        help="只触发打包并打印 queue_id，不等待。商店打包很慢，版本创建放在这一步之后。",
    )
    parser.add_argument(
        "--queue-id",
        type=int,
        help="等待已触发的 queue item，成功后下载并校验 IPA",
    )
    args = parser.parse_args()
    version = args.version.strip()
    branch = args.branch.strip() or DEFAULT_BRANCH
    # 商店版本号固定 x.y.z。拒绝 7.120、7.120.0-ED 这类写法，避免和包内版本对不上。
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        sys.exit("版本号必须是 x.y.z")
    if args.trigger_only and args.queue_id is not None:
        sys.exit("--trigger-only 和 --queue-id 不能同时使用")

    env_path = resolve_env_path()
    env = load_env(env_path)
    job_url = env.get("JENKINS_JOB_URL", "").rstrip("/") + "/"
    base_url = env.get("JENKINS_IPA_URL", "")
    if not base_url.endswith("/"):
        base_url += "/"
    if not job_url.startswith("http"):
        sys.exit(f"{env_path} 缺少 JENKINS_JOB_URL")
    user = env.get("JENKINS_USER", "").strip()
    password = env.get("JENKINS_PASSWORD", "").strip()
    if not user or not password:
        sys.exit(f"{env_path} 缺少 JENKINS_USER 或 JENKINS_PASSWORD")

    client = JenkinsClient(user, password)
    if args.queue_id is None:
        queue_id = trigger_build(client, job_url, branch)
        print(
            f"已触发 Jenkins 打包 BRANCH_NAME={branch} queue/{queue_id}",
            file=sys.stderr,
            flush=True,
        )
    else:
        queue_id = args.queue_id
    if args.trigger_only:
        # 立刻返回，让调用方在打包的几十分钟里去 App Store Connect 创建版本。
        print(json.dumps({
            "version": version,
            "branch": branch,
            "queue_id": queue_id,
        }, ensure_ascii=False))
        return

    print(
        f"等待 Jenkins 打包，通常 30–90 分钟，最多 2 小时。queue/{queue_id}",
        file=sys.stderr,
        flush=True,
    )
    build = wait_for_build(client, job_url, queue_id)

    notes = json.loads(NOTES_PATH.read_text(encoding="utf-8"))
    # 九个语言共用这一条。Jenkins 会自己上传构建，这里不再下载 IPA。
    whats_new = random.choice(notes)

    print(json.dumps({
        "version": version,
        "branch": branch,
        "jenkins_build": build["build_number"],
        "whats_new": whats_new,
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
