#!/usr/bin/env python3
"""调试包升版纯函数单测：patch+1、README/CHANGELOG、主干改 feat/har-debug。"""

from __future__ import annotations

import unittest

from version_bump import (
    VersionError,
    bump_changelog,
    bump_debug_patch,
    bump_oh_package,
    bump_readme,
    collect_module_actions,
    parse_build_modules,
    working_branch_for,
)


class BumpTests(unittest.TestCase):
    def test_patch_from_release(self) -> None:
        self.assertEqual(bump_debug_patch("1.8.0"), "1.8.1")

    def test_patch_from_debug(self) -> None:
        self.assertEqual(bump_debug_patch("1.7.2"), "1.7.3")

    def test_modules(self) -> None:
        self.assertEqual(
            parse_build_modules("# x\nBUILD_MODULE=bridge,browser\n"),
            ["bridge", "browser"],
        )

    def test_oh_and_sibling(self) -> None:
        text = '{\n  "name": "@yangcong/browser",\n  "version": "1.8.0",\n  "dependencies": {\n    "@yangcong/bridge": "1.8.0"\n  }\n}\n'
        out = bump_oh_package(text, "1.8.1", ["@yangcong/bridge"])
        self.assertIn('"version": "1.8.1"', out)
        self.assertIn('"@yangcong/bridge": "1.8.1"', out)

    def test_readme(self) -> None:
        self.assertIn(
            "1.8.1",
            bump_readme("## 最新版本：1.8.0\n[更新日志](./CHANGELOG.md)\n", "1.8.1"),
        )

    def test_changelog_insert(self) -> None:
        text = "## 更新日志：\n\n### 1.8.0\n测试\n"
        out = bump_changelog(text, "1.8.1", "调试包自动升版")
        self.assertTrue(out.index("### 1.8.1") < out.index("### 1.8.0"))

    def test_master_uses_auto_branch(self) -> None:
        self.assertEqual(working_branch_for("master"), "feat/har-debug")
        self.assertEqual(working_branch_for("feat/testskill"), "feat/testskill")

    def test_collect_actions(self) -> None:
        files = {
            "bridge/oh-package.json5": '{"name":"@yangcong/bridge","version":"1.8.0"}',
            "bridge/README.md": "## 最新版本：1.8.0\n",
            "bridge/CHANGELOG.md": "## 更新日志：\n\n### 1.8.0\nx\n",
        }
        actions = collect_module_actions(
            modules=["bridge"],
            files=files,
            new_version="1.8.1",
            sibling_names=["@yangcong/bridge"],
        )
        paths = [item["file_path"] for item in actions]
        self.assertEqual(
            paths,
            ["bridge/oh-package.json5", "bridge/README.md", "bridge/CHANGELOG.md"],
        )

    def test_illegal_version(self) -> None:
        with self.assertRaises(VersionError):
            bump_debug_patch("1.8")


if __name__ == "__main__":
    unittest.main()
