#!/usr/bin/env python3
"""line_config 单测：未知 line、alias、specs project 解析。"""

from __future__ import annotations

import unittest
from pathlib import Path

from line_config import (
    get_line,
    load_lines_config,
    resolve_pod_name,
    resolve_specs_project_id,
)


class TestLineConfig(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = load_lines_config()

    def test_load_has_middleschool(self):
        self.assertIn("middleschool", self.config["lines"])
        line = get_line(self.config, "middleschool")
        self.assertEqual(line["specs_project_id"], 175)
        self.assertEqual(self.config["platform_specs_project_id"], 1044)

    def test_unknown_line_raises(self):
        with self.assertRaises(ValueError):
            get_line(self.config, "unknown_line")

    def test_resolve_pod_name_alias(self):
        aliases = get_line(self.config, "middleschool")["name_aliases"]
        self.assertEqual(
            resolve_pod_name("UpdateVersionComponent", aliases),
            "YCVersionCheckComponent",
        )
        self.assertEqual(resolve_pod_name("YCUtils", aliases), "YCMathUtils")
        self.assertEqual(resolve_pod_name("YCFoo", aliases), "YCFoo")

    def test_platform_pod_uses_platform_specs(self):
        line_cfg = get_line(self.config, "middleschool")
        pid = resolve_specs_project_id(self.config, line_cfg, "YCPlatformFoo")
        self.assertEqual(pid, 1044)

    def test_normal_pod_uses_line_specs(self):
        line_cfg = get_line(self.config, "middleschool")
        pid = resolve_specs_project_id(self.config, line_cfg, "YCFoo")
        self.assertEqual(pid, 175)

    def test_custom_config_path(self):
        path = Path(__file__).resolve().parent.parent / "config" / "lines.json"
        cfg = load_lines_config(path)
        self.assertEqual(cfg["gitlab_host"], "https://gitlab.yc345.tv")


if __name__ == "__main__":
    unittest.main()
