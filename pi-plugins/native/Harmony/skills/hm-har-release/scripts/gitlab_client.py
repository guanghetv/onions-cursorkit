"""GitLab API v4（标准库 urllib，无第三方依赖）。

用途：列 Tag、读文件、在 master/main 提交升版、创建缺失的正式 Tag。
Token 优先级：GITLAB_PRIVATE_TOKEN / YC_GITLAB_TOKEN > skill config/gitlab.json
> ~/.config/ycmath-native/<skill>/gitlab.json。
项目 ID 使用 path 编码，例如 harmony/sdk/ycweb → harmony%2Fsdk%2Fycweb。
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

DEFAULT_HOST = "https://gitlab.yc345.tv"
DEFAULT_TIMEOUT_SECONDS = 30


class GitLabError(Exception):
    """GitLab 鉴权或 HTTP 失败。status_code 便于识别 404（Tag/分支不存在）。"""

    def __init__(self, message: str, status_code: int = 0) -> None:
        super().__init__(message)
        self.status_code = status_code


def _read_json(path: Path) -> Dict[str, Any]:
    """读 JSON 对象；文件不存在或非对象时返回空 dict。"""
    if not path.is_file():
        return {}
    loaded = json.loads(path.read_text(encoding="utf-8"))
    return loaded if isinstance(loaded, dict) else {}


def load_gitlab_config(config_path: Optional[Path] = None) -> Dict[str, str]:
    """读 host + token。

    优先级：环境变量 > 显式路径 / skill 内 config/gitlab.json（gitignore）
    > ~/.config/ycmath-native/<skill>/gitlab.json。Token 禁止入库。
    """
    skill_root = Path(__file__).resolve().parent.parent
    injected = (
        Path.home() / ".config" / "ycmath-native" / skill_root.name / "gitlab.json"
    )
    if config_path is not None:
        data = _read_json(config_path)
    else:
        local = skill_root / "config" / "gitlab.json"
        data = _read_json(local) or _read_json(injected)
    host = (
        os.environ.get("GITLAB_HOST")
        or os.environ.get("YC_GITLAB_HOST")
        or data.get("gitlab_host")
        or DEFAULT_HOST
    )
    token = (
        os.environ.get("GITLAB_PRIVATE_TOKEN")
        or os.environ.get("YC_GITLAB_TOKEN")
        or data.get("token")
        or ""
    )
    return {
        "gitlab_host": str(host).rstrip("/"),
        "token": str(token).strip(),
    }


class GitLabClient:
    """GitLab REST 薄封装。gitlab_path 形如 harmony/sdk/ycweb，不要带 .git。"""
    def __init__(self, host: str, token: str) -> None:
        self.host = host.rstrip("/")
        self.token = token

    @classmethod
    def from_config(cls, config_path: Optional[Path] = None) -> "GitLabClient":
        """从配置构造客户端；没有 token 直接失败，避免后续 401 不好读。"""
        cfg = load_gitlab_config(config_path)
        if not cfg["token"]:
            raise GitLabError(
                "缺少 GitLab token：复制 config/gitlab.example.json 为 "
                "config/gitlab.json 或 ~/.config/ycmath-native/<skill>/gitlab.json "
                "并填写 token，或设置 GITLAB_PRIVATE_TOKEN / YC_GITLAB_TOKEN"
            )
        return cls(cfg["gitlab_host"], cfg["token"])

    def _project(self, gitlab_path: str) -> str:
        """把 harmony/sdk/ycweb 编成 URL 路径段。"""
        path = (gitlab_path or "").strip().strip("/")
        if not path:
            raise GitLabError("缺少 gitlab_path")
        return urllib.parse.quote(path, safe="")

    def request(
        self,
        method: str,
        path: str,
        *,
        params: Optional[Dict[str, Any]] = None,
        json_body: Any = None,
        raw: bool = False,
    ) -> Tuple[int, Any]:
        """发 /api/v4 请求。raw=True 返回字符串（文件 raw）；否则尝试 JSON。"""
        if not path.startswith("/"):
            path = "/" + path
        url = "{0}/api/v4{1}".format(self.host, path)
        if params:
            query = urllib.parse.urlencode(
                {k: v for k, v in params.items() if v is not None}
            )
            url = "{0}?{1}".format(url, query)
        data = None
        headers = {"PRIVATE-TOKEN": self.token}
        if json_body is not None:
            data = json.dumps(json_body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(url, data=data, headers=headers, method=method.upper())
        try:
            with urllib.request.urlopen(req, timeout=DEFAULT_TIMEOUT_SECONDS) as resp:
                status = resp.getcode()
                body = resp.read()
        except urllib.error.HTTPError as exc:
            err = exc.read().decode("utf-8", errors="replace") if exc.fp else ""
            raise GitLabError(
                "GitLab HTTP {0}: {1}".format(exc.code, err[:300]),
                status_code=exc.code,
            ) from exc
        if not body:
            return status, None
        text = body.decode("utf-8", errors="replace")
        if raw:
            return status, text
        try:
            return status, json.loads(text)
        except ValueError:
            return status, text

    def list_tag_names(self, gitlab_path: str, per_page: int = 100) -> List[str]:
        """按 updated desc 返回 Tag 名。第一项即最近动过的 Tag，供 --latest-tag 使用。"""
        encoded = self._project(gitlab_path)
        _st, body = self.request(
            "GET",
            "/projects/{0}/repository/tags".format(encoded),
            params={"order_by": "updated", "sort": "desc", "per_page": str(per_page)},
        )
        if not isinstance(body, list):
            raise GitLabError("GitLab tags 响应不是列表")
        names: List[str] = []
        for item in body:
            if isinstance(item, dict) and item.get("name"):
                names.append(str(item["name"]))
        return names

    def get_tag(self, gitlab_path: str, tag: str) -> Dict[str, Any]:
        """读单个 Tag。不存在时 GitLab 返回 404，由调用方决定是否创建。"""
        encoded = self._project(gitlab_path)
        tag_enc = urllib.parse.quote(tag, safe="")
        _st, body = self.request(
            "GET",
            "/projects/{0}/repository/tags/{1}".format(encoded, tag_enc),
        )
        return body if isinstance(body, dict) else {}

    def create_tag(self, gitlab_path: str, tag: str, ref: str, message: str = "") -> Dict[str, Any]:
        """在 ref（分支名或 SHA）上创建轻量/附注 Tag。名字必须与用户输入完全一致。"""
        encoded = self._project(gitlab_path)
        params = {"tag_name": tag, "ref": ref}
        if message:
            params["message"] = message
        _st, body = self.request(
            "POST",
            "/projects/{0}/repository/tags".format(encoded),
            params=params,
        )
        return body if isinstance(body, dict) else {}

    def list_tree(
        self,
        gitlab_path: str,
        ref: str,
        path: str = "",
        recursive: bool = False,
    ) -> List[Dict[str, Any]]:
        """列仓库目录。新库推断 BUILD_MODULE 时只扫根目录。"""
        encoded = self._project(gitlab_path)
        items: List[Dict[str, Any]] = []
        page = 1
        while True:
            params = {
                "ref": ref,
                "path": path,
                "recursive": "true" if recursive else "false",
                "per_page": "100",
                "page": str(page),
            }
            _st, body = self.request(
                "GET",
                "/projects/{0}/repository/tree".format(encoded),
                params=params,
            )
            if not isinstance(body, list):
                raise GitLabError("GitLab tree 响应不是列表")
            items.extend(item for item in body if isinstance(item, dict))
            if len(body) < 100:
                break
            page += 1
            if page > 20:
                break
        return items

    def get_file(self, gitlab_path: str, file_path: str, ref: str) -> str:
        """按分支/Tag/SHA 取文件原文（json5 / markdown）。"""
        encoded = self._project(gitlab_path)
        file_enc = urllib.parse.quote(file_path, safe="")
        _st, body = self.request(
            "GET",
            "/projects/{0}/repository/files/{1}/raw".format(encoded, file_enc),
            params={"ref": ref},
            raw=True,
        )
        return body if isinstance(body, str) else ""

    def get_branch(self, gitlab_path: str, branch: str) -> Dict[str, Any]:
        """读分支 HEAD。用于确认 master/main 是否存在。"""
        encoded = self._project(gitlab_path)
        br = urllib.parse.quote(branch, safe="")
        _st, body = self.request(
            "GET",
            "/projects/{0}/repository/branches/{1}".format(encoded, br),
        )
        return body if isinstance(body, dict) else {}

    def commit_actions(
        self,
        gitlab_path: str,
        branch: str,
        message: str,
        actions: List[Dict[str, str]],
    ) -> Dict[str, Any]:
        """一次 commit 多个 update/create。actions 格式见 GitLab Commits API。"""
        encoded = self._project(gitlab_path)
        _st, body = self.request(
            "POST",
            "/projects/{0}/repository/commits".format(encoded),
            json_body={
                "branch": branch,
                "commit_message": message,
                "actions": actions,
            },
        )
        return body if isinstance(body, dict) else {"raw": body}
