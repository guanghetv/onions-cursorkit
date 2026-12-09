"""Jenkins HTTP 客户端：crumb CSRF + 预发 Basic Auth。

本机不跑 hvigor / ohpm，只负责读任务参数和 POST buildWithParameters。
部分 Jenkins 对未带 Authorization 的请求返回 403 而非 401，因此每个请求都带 Basic。
cookie jar 用于 crumb 与后续 POST 共用同一会话。

鉴权优先级：环境变量 > skill config/jenkins.json（gitignore）
> ~/.config/ycmath-native/<skill>/jenkins.json。Token 禁止入库。
默认 job 仍可读 har-release；har_debug.py 会把 self.job 切到 har-debug。
"""

from __future__ import annotations

import base64
import http.cookiejar
import json
import os
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


class JenkinsError(Exception):
    """Jenkins HTTP、鉴权或 crumb 失败。不要把 token 打进日志。"""


def _read_json(path: Path) -> Dict[str, Any]:
    """读 JSON 对象；文件不存在或非对象时返回空 dict。"""
    if not path.is_file():
        return {}
    loaded = json.loads(path.read_text(encoding="utf-8"))
    return loaded if isinstance(loaded, dict) else {}


def load_jenkins_config(config_path: Optional[Path] = None) -> Dict[str, str]:
    """读取 Jenkins 地址、任务名、账号。

    鉴权优先级：环境变量 > 显式路径 / skill 内 config/jenkins.json（gitignore）
    > ~/.config/ycmath-native/<skill>/jenkins.json。Token 禁止入库。
    """
    skill_root = Path(__file__).resolve().parent.parent
    injected = (
        Path.home() / ".config" / "ycmath-native" / skill_root.name / "jenkins.json"
    )
    if config_path is not None:
        data = _read_json(config_path)
    else:
        local = skill_root / "config" / "jenkins.json"
        data = _read_json(local) or _read_json(injected)
    base_url = (
        os.environ.get("JENKINS_OH_URL")
        or data.get("base_url")
        or "https://jenkins-oh.yc345.tv"
    ).rstrip("/")
    job = os.environ.get("JENKINS_OH_JOB") or data.get("job") or "har-release"
    debug_job = (
        os.environ.get("JENKINS_OH_DEBUG_JOB") or data.get("debug_job") or "har-debug"
    )
    user = os.environ.get("JENKINS_OH_USER") or data.get("user") or ""
    token = os.environ.get("JENKINS_OH_TOKEN") or data.get("api_token") or ""
    return {
        "base_url": str(base_url),
        "job": str(job),
        "debug_job": str(debug_job),
        "user": str(user).strip(),
        "api_token": str(token).strip(),
    }


class JenkinsClient:
    """对单个 job 发 crumb + buildWithParameters。self.job 可在运行时改成 har-debug。"""

    def __init__(self, config: Dict[str, str]) -> None:
        self.base_url = config["base_url"].rstrip("/")
        self.job = config["job"]
        self.user = config["user"]
        self.api_token = config["api_token"]
        cookie_jar = http.cookiejar.CookieJar()
        self._opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(cookie_jar)
        )

    def require_auth(self) -> None:
        """无 user/token 时提前失败，避免打出含糊的 403。"""
        if not self.user or not self.api_token:
            raise JenkinsError(
                "缺少 Jenkins 鉴权：复制 config/jenkins.example.json 为 "
                "config/jenkins.json 或 ~/.config/ycmath-native/<skill>/jenkins.json "
                "并填写 user/api_token，或设置 JENKINS_OH_USER / JENKINS_OH_TOKEN"
            )

    def job_url(self) -> str:
        """任务根 URL。中文 View 名不要拼进路径，直接 /job/<任务名>。"""
        encoded = urllib.parse.quote(self.job, safe="")
        return "{0}/job/{1}".format(self.base_url, encoded)

    def _request(
        self,
        method: str,
        url: str,
        *,
        data: Optional[bytes] = None,
        headers: Optional[Dict[str, str]] = None,
        form: Optional[Dict[str, str]] = None,
    ) -> Tuple[int, Dict[str, str], bytes]:
        """底层请求。form 会 urlencode；始终带 Basic Auth。"""
        self.require_auth()
        hdrs = dict(headers or {})
        token = base64.b64encode(
            "{0}:{1}".format(self.user, self.api_token).encode("utf-8")
        ).decode("ascii")
        hdrs["Authorization"] = "Basic {0}".format(token)
        body = data
        if form is not None:
            body = urllib.parse.urlencode(form).encode("utf-8")
            hdrs.setdefault("Content-Type", "application/x-www-form-urlencoded")
        req = urllib.request.Request(url, data=body, headers=hdrs, method=method)
        try:
            with self._opener.open(req, timeout=30) as resp:
                raw = resp.read()
                resp_headers = {k.lower(): v for k, v in resp.headers.items()}
                return resp.status, resp_headers, raw
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:500]
            raise JenkinsError(
                "Jenkins {0} {1} → HTTP {2}: {3}".format(
                    method, url, exc.code, detail or exc.reason
                )
            ) from exc
        except urllib.error.URLError as exc:
            raise JenkinsError("无法连接 Jenkins: {0}".format(exc.reason)) from exc

    def crumb(self) -> Dict[str, str]:
        """取 CSRF crumb，返回 {请求头名: crumb 值}，供 POST 使用。"""
        url = "{0}/crumbIssuer/api/json".format(self.base_url)
        _, _, raw = self._request("GET", url)
        payload = json.loads(raw.decode("utf-8"))
        field = payload.get("crumbRequestField")
        crumb = payload.get("crumb")
        if not field or not crumb:
            raise JenkinsError("crumbIssuer 返回缺少 crumb")
        return {str(field): str(crumb)}

    def job_info(self) -> Dict[str, Any]:
        """任务 JSON。tree 只拉参数定义，避免整页过大。"""
        url = "{0}/api/json?tree=name,url,property[parameterDefinitions[name,type,description,defaultParameterValue[value],choices]]".format(
            self.job_url()
        )
        _, _, raw = self._request("GET", url)
        return json.loads(raw.decode("utf-8"))

    def parameter_definitions(self) -> List[Dict[str, Any]]:
        """展开 property[].parameterDefinitions，供校验 REGISTRY_SELECT 下拉。"""
        info = self.job_info()
        defs: List[Dict[str, Any]] = []
        for prop in info.get("property") or []:
            defs.extend(prop.get("parameterDefinitions") or [])
        return defs

    def trigger_build(self, params: Dict[str, str]) -> str:
        """POST buildWithParameters。成功时 Location 一般是 queue/item/N/。"""
        headers = self.crumb()
        url = "{0}/buildWithParameters".format(self.job_url())
        status, resp_headers, _ = self._request(
            "POST", url, headers=headers, form=params
        )
        location = resp_headers.get("location") or ""
        if status not in (200, 201) and not location:
            raise JenkinsError("触发构建失败 HTTP {0}".format(status))
        return location

    def build_info(self, number: int) -> Dict[str, Any]:
        """查询已入队后的构建号：result / building / url。"""
        url = "{0}/{1}/api/json".format(self.job_url(), int(number))
        _, _, raw = self._request("GET", url)
        return json.loads(raw.decode("utf-8"))
