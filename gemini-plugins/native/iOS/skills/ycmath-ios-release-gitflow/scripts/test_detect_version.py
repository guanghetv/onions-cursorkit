#!/usr/bin/env python3
"""测试 YCMath iOS 工程版本号识别与改写。"""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path


DETECT_SCRIPT = Path(__file__).with_name("detect_version.py")
BUMP_SCRIPT = Path(__file__).with_name("bump_version.py")


class DetectVersionTests(unittest.TestCase):
    """验证版本号提取、冲突检测和版本推导。"""

    def run_detector(self, content: str, *args: str) -> subprocess.CompletedProcess:
        """创建临时工程配置并运行检测脚本。"""
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory) / "project.pbxproj"
            project.write_text(content, encoding="utf-8")
            return subprocess.run(
                ["python3", str(DETECT_SCRIPT), "--project-file", str(project), "--json", *args],
                check=False,
                capture_output=True,
                text=True,
            )

    def test_extracts_unique_app_version_and_preserves_suffix_variants(self) -> None:
        """忽略占位 target，并把环境后缀归一为同一正式版本。"""
        result = self.run_detector(
            """
            MARKETING_VERSION = 7.114.0;
            MARKETING_VERSION = "7.114.0-stage";
            MARKETING_VERSION = "7.114.0-EDOnline";
            MARKETING_VERSION = 1.0;
            """
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["version"], "7.114.0")

    def test_fails_when_project_contains_multiple_real_versions(self) -> None:
        """主工程存在多个正式版本时不得猜测。"""
        result = self.run_detector(
            """
            MARKETING_VERSION = 7.114.0;
            MARKETING_VERSION = 7.115.0;
            """
        )

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("多个候选版本", result.stderr)

    def test_derives_next_hotfix_patch(self) -> None:
        """HotFix 版本由工程正式版本自动递增 patch。"""
        result = self.run_detector(
            "MARKETING_VERSION = 7.114.0;",
            "--next-hotfix",
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["base_version"], "7.114.0")
        self.assertEqual(payload["version"], "7.114.1")

    def test_derives_next_minor_and_resets_patch(self) -> None:
        """开启新版本时，未指定则 minor +1、patch 归零。"""
        result = self.run_detector(
            "MARKETING_VERSION = 7.115.0;",
            "--next-minor",
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["base_version"], "7.115.0")
        self.assertEqual(payload["version"], "7.116.0")


class BumpVersionTests(unittest.TestCase):
    """验证全 target 版本号改写。"""

    def run_bumper(self, content: str, *args: str):
        """在临时工程文件上执行 bump，并返回结果与改写后文本。"""
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory) / "project.pbxproj"
            project.write_text(content, encoding="utf-8")
            result = subprocess.run(
                ["python3", str(BUMP_SCRIPT), "--project-file", str(project), *args],
                check=False,
                capture_output=True,
                text=True,
            )
            return result, project.read_text(encoding="utf-8")

    def test_updates_semver_targets_and_preserves_suffixes(self) -> None:
        """只改 x.y.z，后缀原样保留；1.0 占位不动。"""
        result, updated = self.run_bumper(
            """
            MARKETING_VERSION = 7.116.0;
            MARKETING_VERSION = "7.116.0-ED";
            MARKETING_VERSION = "7.116.0-stage";
            MARKETING_VERSION = "7.116.0-EDOnline";
            MARKETING_VERSION = 1.0;
            """,
            "--to",
            "7.117.0",
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("MARKETING_VERSION = 7.117.0;", updated)
        self.assertIn('MARKETING_VERSION = "7.117.0-ED";', updated)
        self.assertIn('MARKETING_VERSION = "7.117.0-stage";', updated)
        self.assertIn('MARKETING_VERSION = "7.117.0-EDOnline";', updated)
        self.assertIn("MARKETING_VERSION = 1.0;", updated)
        self.assertNotIn("7.116.0", updated)
        self.assertNotIn('MARKETING_VERSION = "7.117.0";', updated)


if __name__ == "__main__":
    unittest.main()
