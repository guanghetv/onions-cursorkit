#!/usr/bin/env python3
"""测试 Releaseing 合入后的飞书机器人通知。"""

import importlib.util
import unittest
from pathlib import Path


SCRIPT = Path(__file__).with_name("notify_release.py")
SPEC = importlib.util.spec_from_file_location("notify_release", SCRIPT)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class NotifyReleaseTests(unittest.TestCase):
    """验证版本消息、@所有人和响应判断。"""

    def test_builds_text_payload_with_all_mention_and_version(self) -> None:
        """通知内容必须动态包含版本并真正 @所有人。"""
        payload = MODULE.build_payload("7.116.0")

        self.assertEqual(payload["msg_type"], "text")
        self.assertEqual(
            payload["content"]["text"],
            '<at user_id="all">所有人</at> 7.116.0版本代码 已经合入到 Releaseing 分支功能',
        )

    def test_builds_start_version_payload(self) -> None:
        """开启新版本后通知 preRelease 升版文案。"""
        payload = MODULE.build_payload("7.117.0", event=MODULE.EVENT_START_VERSION)

        self.assertEqual(payload["msg_type"], "text")
        self.assertEqual(
            payload["content"]["text"],
            "preRelease 已经升级为新版本 7.117.0",
        )

    def test_rejects_invalid_version(self) -> None:
        """版本必须是三段式，避免发送占位文案。"""
        with self.assertRaises(ValueError):
            MODULE.build_payload("7.xxx")

    def test_rejects_unknown_event(self) -> None:
        """未知事件不得发送。"""
        with self.assertRaises(ValueError):
            MODULE.build_payload("7.116.0", event="unknown")

    def test_accepts_success_response(self) -> None:
        """飞书返回 code=0 才算成功。"""
        MODULE.validate_response({"code": 0, "msg": "success"})

    def test_rejects_failed_response(self) -> None:
        """飞书业务错误必须作为通知失败上报。"""
        with self.assertRaises(RuntimeError):
            MODULE.validate_response({"code": 19002, "msg": "params error"})

    def test_uses_builtin_webhook_by_default(self) -> None:
        """未显式配置时使用脚本内置机器人地址。"""
        self.assertEqual(
            MODULE.resolve_webhook(None),
            MODULE.DEFAULT_WEBHOOK,
        )
        self.assertIn(
            "0a52c26d-db2f-4bdc-b2ae-fe8fef5650b9",
            MODULE.DEFAULT_WEBHOOK,
        )


if __name__ == "__main__":
    unittest.main()
