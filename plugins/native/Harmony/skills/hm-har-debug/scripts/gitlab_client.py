"""GitLab API v4（标准库 urllib，无第三方依赖）。

用途：按 updated_desc 取最新分支、读模块版本文件、在 feat/har-debug 提交调试升版。
Token 优先级：GITLAB_PRIVATE_TOKEN / YC_GITLAB_TOKEN > config/gitlab.json。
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
    """GitLab 鉴权或 HTTP 失败。status_code 便于识别 404。"""

    def __init__(self, message: str, status_code: int = 0) -> None:
        super().__init__(message)
        self.status_code = status_code


def load_gitlab_config(config_path: Optional[Path] = None) -> Dict[str, str]:
    """读 host + token。配置文件默认在 skill 根目录 config/gitlab.json。"""
    skill_root = Path(__file__).resolve().parent.parent
    path = config_path or skill_root / "config" / "gitlab.json"
    data: Dict[str, Any] = {}
    if path.is_file():
        loaded = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            data = loaded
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
        """从配置构造客户端；没有 token 直接失败。"""
        cfg = load_gitlab_config(config_path)
        if not cfg["token"]:
            raise GitLabError(
                "缺少 GitLab token：填写 config/gitlab.json 的 token，"
                "或设置 GITLAB_PRIVATE_TOKEN / YC_GITLAB_TOKEN"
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
        """发 /api/v4 请求。raw=True 返回字符串；否则尝试 JSON。"""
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

    def list_branches(self, gitlab_path: str, per_page: int = 50) -> List[Dict[str, Any]]:
        """sort=updated_desc：第一项即最近更新的分支（最新 commit 所在处）。"""
        encoded = self._project(gitlab_path)
        _st, body = self.request(
            "GET",
            "/projects/{0}/repository/branches".format(encoded),
            params={"sort": "updated_desc", "per_page": str(per_page)},
        )
        if not isinstance(body, list):
            raise GitLabError("GitLab branches 响应不是列表")
        return [item for item in body if isinstance(item, dict)]

    def get_file(self, gitlab_path: str, file_path: str, ref: str) -> str:
        """按分支/SHA 取文件原文。"""
        encoded = self._project(gitlab_path)
        file_enc = urllib.parse.quote(file_path, safe="")
        _st, body = self.request(
            "GET",
            "/projects/{0}/repository/files/{1}/raw".format(encoded, file_enc),
            params={"ref": ref},
            raw=True,
        )
        return body if isinstance(body, str) else ""

    def file_exists(self, gitlab_path: str, file_path: str, ref: str) -> bool:
        """404 视为不存在；其它错误继续抛出。"""
        try:
            self.get_file(gitlab_path, file_path, ref)
            return True
        except GitLabError as exc:
            if exc.status_code == 404:
                return False
            raise

    def get_branch(self, gitlab_path: str, branch: str) -> Dict[str, Any]:
        """读分支 HEAD，用于判断 feat/har-debug 是否已存在。"""
        encoded = self._project(gitlab_path)
        br = urllib.parse.quote(branch, safe="")
        _st, body = self.request(
            "GET",
            "/projects/{0}/repository/branches/{1}".format(encoded, br),
        )
        return body if isinstance(body, dict) else {}

    def create_branch(self, gitlab_path: str, branch: str, ref: str) -> Dict[str, Any]:
        """从 ref（通常是最新 commit SHA）拉出工作分支。"""
        encoded = self._project(gitlab_path)
        _st, body = self.request(
            "POST",
            "/projects/{0}/repository/branches".format(encoded),
            params={"branch": branch, "ref": ref},
        )
        return body if isinstance(body, dict) else {}

    def delete_branch(self, gitlab_path: str, branch: str) -> None:
        """删除工作分支后再按最新 SHA 重建，避免 feat/har-debug 落后于 master。"""
        encoded = self._project(gitlab_path)
        br = urllib.parse.quote(branch, safe="")
        self.request(
            "DELETE",
            "/projects/{0}/repository/branches/{1}".format(encoded, br),
        )

    def commit_actions(
        self,
        gitlab_path: str,
        branch: str,
        message: str,
        actions: List[Dict[str, str]],
    ) -> Dict[str, Any]:
        """一次 commit 多个 update/create（oh-package / README / CHANGELOG）。"""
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
