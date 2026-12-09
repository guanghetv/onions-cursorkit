#!/usr/bin/env python3
import unittest
from version_bump import (
    bump_platform_version,
    detect_host_marketing_version,
    next_business_version,
    suggest_platform_bump,
    uses_host_version_scheme,
)


class TestVersionBump(unittest.TestCase):
    def test_host_version(self):
        content = "MARKETING_VERSION = 7.114.0;\n"
        self.assertEqual(detect_host_marketing_version(content), "7.114.0")

    def test_business_next(self):
        self.assertEqual(next_business_version("7.114.0", []), "7.114.0.1")
        self.assertEqual(
            next_business_version("7.114.0", ["7.114.0.1", "7.113.0.9"]),
            "7.114.0.2",
        )

    def test_host_version_scheme_follows_established_tag_format(self):
        self.assertTrue(
            uses_host_version_scheme(["7.113.0.1", "7.114.0.1", "7.114.0.2"])
        )
        self.assertFalse(
            uses_host_version_scheme(["2.53.0", "2.54.0", "2.54.1"])
        )

    def test_single_accidental_host_tag_does_not_replace_semver_history(self):
        self.assertFalse(
            uses_host_version_scheme(
                ["2.52.0", "2.53.0", "2.54.0", "2.54.1", "7.115.0.1"]
            )
        )

    def test_platform_bump(self):
        self.assertEqual(bump_platform_version("1.1.0", "patch"), "1.1.1")
        self.assertEqual(bump_platform_version("1.1.0", "minor"), "1.2.0")

    def test_suggest_default_patch_when_empty(self):
        level, reason = suggest_platform_bump(
            {"files_changed": 0, "insertions": 0, "deletions": 0, "paths": []}
        )
        self.assertEqual(level, "patch")
        self.assertIn("强制发版", reason)


if __name__ == "__main__":
    unittest.main()
