#!/usr/bin/env python3
"""正式包门禁单测：Tag 形态、MASTER_CHECK、库名别名、最新 Tag 挑选。不连 Jenkins。"""

from __future__ import annotations

import unittest

from har_release import (
    ReleaseError,
    compose_params,
    pick_latest_release_tag,
    resolve_registry,
    validate_master_check,
    validate_tag,
)


class TagTests(unittest.TestCase):
    def test_accept_baseline(self) -> None:
        self.assertEqual(validate_tag("1.2.0"), "1.2.0")
        self.assertEqual(validate_tag("v2.15.0"), "v2.15.0")
        self.assertEqual(validate_tag("TAG_V1.6.0"), "TAG_V1.6.0")

    def test_version_from_tag(self) -> None:
        from har_release import version_from_tag

        self.assertEqual(version_from_tag("TAG_V1.9.0"), "1.9.0")
        self.assertEqual(version_from_tag("1.9.0"), "1.9.0")

    def test_reject_four_segment(self) -> None:
        with self.assertRaises(ReleaseError):
            validate_tag("1.2.0.3")

    def test_reject_nonzero_patch(self) -> None:
        with self.assertRaises(ReleaseError):
            validate_tag("1.2.1")

    def test_reject_two_segment(self) -> None:
        with self.assertRaises(ReleaseError):
            validate_tag("1.2")


class MasterCheckTests(unittest.TestCase):
    def test_zh(self) -> None:
        self.assertEqual(validate_master_check("是"), "是")
        self.assertEqual(validate_master_check("否"), "否")

    def test_alias(self) -> None:
        self.assertEqual(validate_master_check("yes"), "是")
        self.assertEqual(validate_master_check("no"), "否")


class RegistryTests(unittest.TestCase):
    def test_case_insensitive(self) -> None:
        self.assertEqual(resolve_registry("network"), "NetWork")

    def test_preference_not_preferences(self) -> None:
        self.assertEqual(resolve_registry("preference"), "ycpreference")
        self.assertEqual(resolve_registry("preferences"), "ycpreferences")

    def test_log_hyphen(self) -> None:
        self.assertEqual(resolve_registry("yclog"), "yc-log")

    def test_proxyserver(self) -> None:
        self.assertEqual(resolve_registry("proxyserver"), "proxyserver")
        self.assertEqual(resolve_registry("ycproxyserver"), "proxyserver")

    def test_unknown(self) -> None:
        with self.assertRaises(ReleaseError):
            resolve_registry("Foo")


class ComposeTests(unittest.TestCase):
    def test_release_params(self) -> None:
        plan = compose_params("release", registry="network", tag="1.2.0")
        self.assertEqual(plan["params"]["REGISTRY_SELECT"], "NetWork")
        self.assertEqual(plan["params"]["TAG_NAME"], "1.2.0")
        self.assertEqual(plan["gitlab_path"], "harmony/features/NetWork")

    def test_proxyserver_gitlab_path(self) -> None:
        plan = compose_params("release", registry="proxyserver", tag="TAG_V1.0.0")
        self.assertEqual(plan["params"]["REGISTRY_SELECT"], "proxyserver")
        self.assertEqual(plan["gitlab_path"], "harmony/sdk/ycproxyserver")

    def test_debug_params(self) -> None:
        plan = compose_params("debug", registry="ycbridge", branch="feat/x")
        self.assertEqual(plan["params"]["BRANCH_NAME"], "feat/x")
        self.assertNotIn("TAG_NAME", plan["params"])

    def test_release_unmapped(self) -> None:
        with self.assertRaises(ReleaseError):
            compose_params("release", registry="ycbridge", tag="1.2.0")


class LatestTagTests(unittest.TestCase):
    def test_picks_first_valid(self) -> None:
        self.assertEqual(
            pick_latest_release_tag(["TAG_V1.8.0", "TAG_V1.7.0"]),
            "TAG_V1.8.0",
        )

    def test_skips_debug_patch(self) -> None:
        self.assertEqual(
            pick_latest_release_tag(["1.8.1", "TAG_V1.7.0"]),
            "TAG_V1.7.0",
        )

    def test_empty(self) -> None:
        with self.assertRaises(ReleaseError):
            pick_latest_release_tag([])

    def test_none_valid(self) -> None:
        with self.assertRaises(ReleaseError):
            pick_latest_release_tag(["1.2.1", "feat/x"])


if __name__ == "__main__":
    unittest.main()
