#!/usr/bin/env python3
"""GitLab API v4 薄封装（urllib + 标准库）。

Token 优先级：环境变量 → skill config/gitlab.json（gitignore）
→ ~/.config/ycmath-native/ycmath-pod-slave-release/gitlab.json。
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from line_config import load_lines_config

DEFAULT_HOST = "https://gitlab.yc345.tv"
DEFAULT_TIMEOUT_SECONDS = 30
SKILL_NAME = "ycmath-pod-slave-release"


def default_gitlab_config_path() -> Path:
    return Path(__file__).resolve().parent.parent / "config" / "gitlab.json"


def injected_gitlab_config_path() -> Path:
    """仓库外注入路径，避免 token 进 git。"""
    return Path.home() / ".config" / "ycmath-native" / SKILL_NAME / "gitlab.json"


def load_gitlab_config(config_path: Optional[Path] = None) -> Dict[str, Any]:
    """读 token/host；显式路径优先，否则 skill 本地再注入目录。"""
    if config_path is not None:
        candidates = [config_path]
    else:
        candidates = [default_gitlab_config_path(), injected_gitlab_config_path()]
    for path in candidates:
        if not path.is_file():
            continue
        with path.open(encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            return data
    return {}


class GitLabError(Exception):
    """GitLab HTTP 非 2xx。"""

    def __init__(self, status_code: int, body: str):
        self.status_code = status_code
        self.body = body
        super().__init__("GitLab HTTP {0}: {1}".format(status_code, body[:200]))


class GitLabClient:
    def __init__(self, host: str, token: str):
        self.host = host.rstrip("/")
        self.token = token
        self.api_base = "{0}/api/v4".format(self.host)

    @classmethod
    def from_env(cls, host: Optional[str] = None) -> "GitLabClient":
        """创建客户端。token：环境变量优先，否则读本机注入的 gitlab.json。"""
        file_cfg = load_gitlab_config()
        token = (
            os.environ.get("GITLAB_PRIVATE_TOKEN")
            or os.environ.get("YC_GITLAB_TOKEN")
            or (file_cfg.get("token") or "").strip()
            or None
        )
        if not token:
            raise GitLabError(
                0,
                "缺少 GitLab token：复制 config/gitlab.example.json 为 "
                "config/gitlab.json 或 ~/.config/ycmath-native/"
                "ycmath-pod-slave-release/gitlab.json 并填写 token，"
                "或设置环境变量 GITLAB_PRIVATE_TOKEN / YC_GITLAB_TOKEN",
            )
        if host is None:
            host = os.environ.get("GITLAB_HOST") or os.environ.get("YC_GITLAB_HOST")
            if not host:
                host = (file_cfg.get("gitlab_host") or "").strip() or None
            if not host:
                try:
                    host = load_lines_config().get("gitlab_host") or DEFAULT_HOST
                except Exception:
                    host = DEFAULT_HOST
        return cls(host, token)

    def request(
        self,
        method: str,
        path: str,
        *,
        params: Optional[Dict[str, Any]] = None,
        json_body: Any = None,
        raw_response: bool = False,
    ) -> Tuple[int, Any]:
        if not path.startswith("/"):
            path = "/" + path
        url = "{0}{1}".format(self.api_base, path)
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
                raw = resp.read()
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="replace") if e.fp else ""
            raise GitLabError(e.code, err_body) from e

        if status < 200 or status >= 300:
            text = raw.decode("utf-8", errors="replace")
            raise GitLabError(status, text)

        if not raw:
            return status, None
        text = raw.decode("utf-8", errors="replace")
        if raw_response:
            return status, text
        try:
            return status, json.loads(text)
        except ValueError:
            return status, text

    def _encode_file_path(self, file_path: str) -> str:
        return urllib.parse.quote(file_path, safe="")

    def get_raw_file(self, project_id, file_path, ref) -> str:
        encoded = self._encode_file_path(file_path)
        path = "/projects/{0}/repository/files/{1}/raw".format(project_id, encoded)
        _status, body = self.request(
            "GET", path, params={"ref": ref}, raw_response=True
        )
        return body if isinstance(body, str) else str(body)

    def file_exists(self, project_id, file_path, ref) -> bool:
        encoded = self._encode_file_path(file_path)
        path = "/projects/{0}/repository/files/{1}".format(project_id, encoded)
        try:
            self.request("HEAD", path, params={"ref": ref})
            return True
        except GitLabError as e:
            if e.status_code == 404:
                return False
            raise

    def commit_actions(self, project_id, branch, message, actions: list) -> dict:
        path = "/projects/{0}/repository/commits".format(project_id)
        payload = {
            "branch": branch,
            "commit_message": message,
            "actions": actions,
        }
        _status, body = self.request("POST", path, json_body=payload)
        return body if isinstance(body, dict) else {"raw": body}

    def create_tag(self, project_id, tag, ref) -> dict:
        path = "/projects/{0}/repository/tags".format(project_id)
        _status, body = self.request(
            "POST", path, params={"tag_name": tag, "ref": ref}
        )
        return body if isinstance(body, dict) else {"raw": body}

    def get_branch(self, project_id, branch) -> dict:
        encoded = urllib.parse.quote(branch, safe="")
        path = "/projects/{0}/repository/branches/{1}".format(project_id, encoded)
        _status, body = self.request("GET", path)
        return body if isinstance(body, dict) else {"raw": body}

    def create_branch(self, project_id, branch, ref) -> dict:
        path = "/projects/{0}/repository/branches".format(project_id)
        _status, body = self.request(
            "POST", path, params={"branch": branch, "ref": ref}
        )
        return body if isinstance(body, dict) else {"raw": body}

    def create_merge_request(self, project_id, source, target, title) -> dict:
        path = "/projects/{0}/merge_requests".format(project_id)
        payload = {
            "source_branch": source,
            "target_branch": target,
            "title": title,
        }
        _status, body = self.request("POST", path, json_body=payload)
        return body if isinstance(body, dict) else {"raw": body}

    def accept_merge_request(self, project_id, mr_iid) -> dict:
        path = "/projects/{0}/merge_requests/{1}/merge".format(project_id, mr_iid)
        _status, body = self.request("PUT", path)
        return body if isinstance(body, dict) else {"raw": body}

    def list_group_projects(self, group_id) -> list:
        projects: List[Any] = []
        page = 1
        per_page = 100
        while True:
            path = "/groups/{0}/projects".format(group_id)
            _status, body = self.request(
                "GET",
                path,
                params={
                    "page": page,
                    "per_page": per_page,
                    "include_subgroups": "true",
                    "simple": "true",
                },
            )
            batch = body if isinstance(body, list) else []
            projects.extend(batch)
            if len(batch) < per_page:
                break
            page += 1
        return projects

    def find_project_in_groups(
        self, group_ids: List[int], name: str
    ) -> Optional[dict]:
        for gid in group_ids:
            for proj in self.list_group_projects(gid):
                if not isinstance(proj, dict):
                    continue
                if proj.get("name") == name or proj.get("path") == name:
                    return proj
        return None
