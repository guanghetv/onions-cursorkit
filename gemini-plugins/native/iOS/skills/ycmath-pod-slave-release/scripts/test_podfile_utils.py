#!/usr/bin/env python3
"""podfile_utils 单测：更新 / 不变 / 缺失。"""

from __future__ import annotations

import unittest

from podfile_utils import update_podfile_version

PODFILE = """
pod 'YCFoo', '1.0.0'
binary_pod 'YCBar', '2.0.0'
"""


class TestUpdatePodfileVersion(unittest.TestCase):
    def test_update(self):
        out, st = update_podfile_version(PODFILE, "YCFoo", "1.1.0")
        self.assertEqual(st, "updated")
        self.assertIn("pod 'YCFoo', '1.1.0'", out)
        self.assertIn("binary_pod 'YCBar', '2.0.0'", out)

    def test_unchanged(self):
        out, st = update_podfile_version(PODFILE, "YCFoo", "1.0.0")
        self.assertEqual(st, "unchanged")
        self.assertEqual(out, PODFILE)

    def test_missing(self):
        out, st = update_podfile_version(PODFILE, "Nope", "1.0.0")
        self.assertEqual(st, "missing")
        self.assertEqual(out, PODFILE)

    def test_binary_pod_update(self):
        out, st = update_podfile_version(PODFILE, "YCBar", "2.1.0")
        self.assertEqual(st, "updated")
        self.assertIn("binary_pod 'YCBar', '2.1.0'", out)

    def test_preserves_trailing_options(self):
        content = "pod 'YCFoo', '1.0.0', :configurations => ['Debug']\n"
        out, st = update_podfile_version(content, "YCFoo", "1.2.0")
        self.assertEqual(st, "updated")
        self.assertEqual(
            out, "pod 'YCFoo', '1.2.0', :configurations => ['Debug']\n"
        )


if __name__ == "__main__":
    unittest.main()
