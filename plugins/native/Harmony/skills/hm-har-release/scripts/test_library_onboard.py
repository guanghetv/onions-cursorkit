#!/usr/bin/env python3
"""新库接入纯函数单测：GitLab 路径、库表、Jenkinsfile 补丁。不连网。"""

from __future__ import annotations

import unittest

from library_onboard import (
    OnboardError,
    default_aliases,
    dump_catalog,
    ensure_registry_choice,
    ensure_switch_case,
    parse_gitlab_path,
    patch_jenkinsfile,
    upsert_library,
)
from version_bump import collect_module_actions, default_build_config, default_module_readme


class ParseGitlabTests(unittest.TestCase):
    def test_https(self) -> None:
        self.assertEqual(
            parse_gitlab_path(
                "https://gitlab.yc345.tv/harmony/sdk/ycproxyserver.git"
            ),
            "harmony/sdk/ycproxyserver",
        )

    def test_ssh(self) -> None:
        self.assertEqual(
            parse_gitlab_path("git@gitlab.yc345.tv:harmony/sdk/ycproxyserver.git"),
            "harmony/sdk/ycproxyserver",
        )

    def test_bare_path(self) -> None:
        self.assertEqual(
            parse_gitlab_path("harmony/sdk/ycproxyserver"),
            "harmony/sdk/ycproxyserver",
        )

    def test_empty(self) -> None:
        with self.assertRaises(OnboardError):
            parse_gitlab_path("")


class CatalogTests(unittest.TestCase):
    def test_insert_before_demo(self) -> None:
        libs = [
            {"name": "ycpoint", "gitlab_path": "harmony/sdk/ycpoint"},
            {"name": "demo", "gitlab_path": "harmony/publish_demo"},
        ]
        out = upsert_library(
            libs, name="proxyserver", gitlab_path="harmony/sdk/ycproxyserver"
        )
        names = [item["name"] for item in out]
        self.assertEqual(names, ["ycpoint", "proxyserver", "demo"])
        self.assertIn("ycproxyserver", out[1]["aliases"])

    def test_update_existing(self) -> None:
        libs = [
            {
                "name": "proxyserver",
                "gitlab_path": "old",
                "release_mapped": True,
                "aliases": [],
            }
        ]
        out = upsert_library(
            libs, name="proxyserver", gitlab_path="harmony/sdk/ycproxyserver"
        )
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["gitlab_path"], "harmony/sdk/ycproxyserver")

    def test_dump_roundtrip_line(self) -> None:
        text = dump_catalog(
            [
                {
                    "name": "proxyserver",
                    "gitlab_path": "harmony/sdk/ycproxyserver",
                    "release_mapped": True,
                    "aliases": ["ycproxyserver"],
                }
            ]
        )
        self.assertIn('"name": "proxyserver"', text)
        self.assertTrue(text.endswith("}\n"))


class JenkinsPatchTests(unittest.TestCase):
    SAMPLE = (
        "        case 'ycpoint': return 'harmony/sdk/ycpoint'\n"
        "        default: return null\n"
        "        choice(name: 'REGISTRY_SELECT', choices: "
        "['ycpoint','ycpreferences','demo'], description: 'x')\n"
    )

    def test_insert_choice_and_case(self) -> None:
        out = patch_jenkinsfile(self.SAMPLE, "proxyserver", "harmony/sdk/ycproxyserver")
        self.assertIn("'proxyserver','demo'", out)
        self.assertIn(
            "case 'proxyserver': return 'harmony/sdk/ycproxyserver'",
            out,
        )

    def test_idempotent(self) -> None:
        once = patch_jenkinsfile(self.SAMPLE, "proxyserver", "harmony/sdk/ycproxyserver")
        twice = patch_jenkinsfile(once, "proxyserver", "harmony/sdk/ycproxyserver")
        self.assertEqual(once, twice)

    def test_choice_helper(self) -> None:
        text = (
            "choice(name: 'REGISTRY_SELECT', choices: ['ycpoint','demo'], "
            "description: 'x')"
        )
        out = ensure_registry_choice(text, "proxyserver")
        self.assertIn("'proxyserver','demo'", out)

    def test_switch_helper(self) -> None:
        text = "        case 'ycpoint': return 'a'\n        default: return null\n"
        out = ensure_switch_case(text, "proxyserver", "harmony/sdk/ycproxyserver")
        self.assertIn("case 'proxyserver':", out)


class BootstrapTemplateTests(unittest.TestCase):
    def test_build_config(self) -> None:
        self.assertIn("BUILD_MODULE=proxyserver", default_build_config(["proxyserver"]))

    def test_readme_has_version_line(self) -> None:
        text = default_module_readme("proxyserver", "1.0.0", "proxyserver")
        self.assertIn("## 最新版本：1.0.0", text)

    def test_create_missing_readme_changelog(self) -> None:
        files = {
            "proxyserver/oh-package.json5": '{"name":"proxyserver","version":"1.0.0"}',
        }
        actions = collect_module_actions(
            modules=["proxyserver"],
            files=files,
            new_version="1.0.0",
            sibling_names=["proxyserver"],
        )
        kinds = {item["file_path"]: item["action"] for item in actions}
        self.assertEqual(kinds["proxyserver/README.md"], "create")
        self.assertEqual(kinds["proxyserver/CHANGELOG.md"], "create")

    def test_aliases_repo_name(self) -> None:
        self.assertEqual(
            default_aliases("proxyserver", "harmony/sdk/ycproxyserver"),
            ["ycproxyserver"],
        )


if __name__ == "__main__":
    unittest.main()
