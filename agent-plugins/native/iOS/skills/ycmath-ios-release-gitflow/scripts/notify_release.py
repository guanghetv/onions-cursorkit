#!/usr/bin/env python3
"""通知飞书机器人：Releaseing 合入或 preRelease 升版。"""

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from typing import Any, Dict, Optional


ENV_NAME = "YCMATH_RELEASE_FEISHU_WEBHOOK"
DEFAULT_WEBHOOK = (
    "https://open.feishu.cn/open-apis/bot/v2/hook/"
    "0a52c26d-db2f-4bdc-b2ae-fe8fef5650b9"
)
WEBHOOK_PREFIX = "https://open.feishu.cn/open-apis/bot/v2/hook/"
EVENT_RELEASE = "release"
EVENT_START_VERSION = "start-version"
EVENTS = (EVENT_RELEASE, EVENT_START_VERSION)


def build_payload(version: str, event: str = EVENT_RELEASE) -> Dict[str, Any]:
    """按事件构造飞书文本；release 会真正 @所有人。"""
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise ValueError(f"版本号非法：{version}")
    if event == EVENT_RELEASE:
        text = (
            f'<at user_id="all">所有人</at> '
            f"{version}版本代码 已经合入到 Releaseing 分支功能"
        )
    elif event == EVENT_START_VERSION:
        text = f"preRelease 已经升级为新版本 {version}"
    else:
        raise ValueError(f"未知事件：{event}")
    return {
        "msg_type": "text",
        "content": {"text": text},
    }


def validate_response(response: Dict[str, Any]) -> None:
    """仅接受飞书明确返回成功的响应。"""
    code = response.get("code", response.get("StatusCode"))
    if code != 0:
        message = response.get("msg", response.get("StatusMessage", "unknown error"))
        raise RuntimeError(f"飞书机器人通知失败：code={code}, msg={message}")


def resolve_webhook(explicit: Optional[str] = None) -> str:
    """按参数、环境变量、内置默认地址的顺序读取 Webhook。"""
    webhook = explicit or os.environ.get(ENV_NAME) or DEFAULT_WEBHOOK
    if not webhook.startswith(WEBHOOK_PREFIX):
        raise RuntimeError("飞书 Webhook 地址非法")
    return webhook


def notify(webhook: str, version: str, event: str = EVENT_RELEASE) -> None:
    """向飞书机器人发送通知并校验业务响应。"""
    body = json.dumps(build_payload(version, event), ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        webhook,
        data=body,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, json.JSONDecodeError) as error:
        raise RuntimeError(f"飞书机器人请求失败：{error}") from error
    validate_response(payload)


def parse_args() -> argparse.Namespace:
    """解析命令行参数。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", required=True, help="三段式版本号，如 7.116.0")
    parser.add_argument(
        "--event",
        choices=EVENTS,
        default=EVENT_RELEASE,
        help="release=合入 Releaseing；start-version=preRelease 升版",
    )
    parser.add_argument(
        "--webhook",
        help="显式 Webhook；默认用内置地址，可用环境变量覆盖",
    )
    return parser.parse_args()


def main() -> int:
    """发送通知；失败返回非零，供发版流程上报。"""
    args = parse_args()
    try:
        webhook = resolve_webhook(args.webhook)
        notify(webhook, args.version, args.event)
    except (RuntimeError, ValueError) as error:
        print(str(error), file=sys.stderr)
        return 1
    print(f"飞书通知成功：event={args.event} version={args.version}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
