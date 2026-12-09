#!/usr/bin/env python3
"""autopublish 计划编排单测：mock local_git，不碰真实仓 / API。"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from podfile_path_utils import LocalPodRef
from autopublish import build_autopublish_plan, execute_one_pod


class TestBuildAutopublishPlan(unittest.TestCase):
    def test_empty_path_list(self):
        client = mock.MagicMock()
        with tempfile.TemporaryDirectory() as tmp:
            host = Path(tmp)
            podfile = host / "Podfile"
            podfile.write_text("# empty\n", encoding="utf-8")
            with mock.patch(
                "autopublish.scan_path_pods", return_value=[]
            ) as scan:
                plan = build_autopublish_plan(
                    host,
                    podfile=podfile,
                    line="middleschool",
                    names=None,
                    client=client,
                    host_version=None,
                )
            scan.assert_called_once()
        self.assertEqual(plan["pods"], [])
        self.assertNotIn("host_version", plan)

    def test_platform_pod_plan_fields(self):
        client = mock.MagicMock()
        ref = LocalPodRef(
            name="YCPlatformVideoPlugins",
            path="/tmp/YCPlatformVideoPlugins",
            kind="platform",
            line_index=3,
            raw_line="pod 'YCPlatformVideoPlugins', :path => '/tmp/YCPlatformVideoPlugins'",
            is_binary_pod=False,
        )
        with tempfile.TemporaryDirectory() as tmp:
            host = Path(tmp)
            podfile = host / "Podfile"
            podfile.write_text(ref.raw_line + "\n", encoding="utf-8")

            with mock.patch(
                "autopublish.scan_path_pods", return_value=[ref]
            ), mock.patch(
                "autopublish.is_git_repo", return_value=True
            ), mock.patch(
                "autopublish.current_branch", return_value="main"
            ), mock.patch(
                "autopublish.list_tags", return_value=["2.14.0", "2.14.1"]
            ), mock.patch(
                "autopublish.diff_stat_since",
                return_value={
                    "files_changed": 2,
                    "insertions": 10,
                    "deletions": 3,
                    "paths": ["Sources/Foo.swift"],
                },
            ) as diff_mock:
                plan = build_autopublish_plan(
                    host,
                    podfile=podfile,
                    line="middleschool",
                    names=None,
                    client=client,
                    host_version=None,
                )
                diff_mock.assert_called_once_with(
                    Path("/tmp/YCPlatformVideoPlugins"), "2.14.1"
                )

        self.assertEqual(len(plan["pods"]), 1)
        pod = plan["pods"][0]
        self.assertEqual(pod["name"], "YCPlatformVideoPlugins")
        self.assertEqual(pod["kind"], "platform")
        self.assertEqual(pod["path"], "/tmp/YCPlatformVideoPlugins")
        self.assertEqual(pod["branch_action"], "noop")
        self.assertEqual(pod["tag"], "2.14.2")
        self.assertEqual(pod["bump_level"], "patch")
        self.assertIn("建议 patch", pod["bump_reason"])
        self.assertEqual(pod["publish_branch"], "main")
        self.assertEqual(
            pod["podfile_rewrite"],
            "pod 'YCPlatformVideoPlugins', '2.14.2'",
        )
        self.assertEqual(pod["status"], "planned")
        self.assertIsNone(pod["error"])
        self.assertNotIn("host_version", plan)

    def test_business_next_and_rewrite(self):
        client = mock.MagicMock()
        ref = LocalPodRef(
            name="YCH5PlusPlugin",
            path="/tmp/YCH5PlusPlugin",
            kind="business",
            line_index=1,
            raw_line="pod 'YCH5PlusPlugin', :path => '/tmp/YCH5PlusPlugin'",
            is_binary_pod=False,
        )
        with tempfile.TemporaryDirectory() as tmp:
            host = Path(tmp)
            podfile = host / "Podfile"
            podfile.write_text(ref.raw_line + "\n", encoding="utf-8")

            with mock.patch(
                "autopublish.scan_path_pods", return_value=[ref]
            ), mock.patch(
                "autopublish.is_git_repo", return_value=True
            ), mock.patch(
                "autopublish.current_branch", return_value="feature/x"
            ), mock.patch(
                "autopublish.list_tags_including_remote",
                return_value=["7.114.0.1", "7.113.0.9"],
            ):
                plan = build_autopublish_plan(
                    host,
                    podfile=podfile,
                    line="middleschool",
                    names=["YCH5PlusPlugin"],
                    client=client,
                    host_version="7.114.0",
                )

        self.assertEqual(plan["host_version"], "7.114.0")
        pod = plan["pods"][0]
        self.assertEqual(pod["kind"], "business")
        self.assertEqual(pod["tag"], "7.114.0.2")
        self.assertEqual(pod["bump_level"], "business")
        self.assertEqual(pod["branch_action"], "direct_tag")
        self.assertEqual(pod["publish_branch"], "feature/x")
        self.assertEqual(
            pod["podfile_rewrite"],
            "pod 'YCH5PlusPlugin', '7.114.0.2'",
        )
        self.assertEqual(pod["status"], "planned")

    def test_force_bump_overrides_suggest(self):
        client = mock.MagicMock()
        ref = LocalPodRef(
            name="YCPlatformFoo",
            path="/tmp/YCPlatformFoo",
            kind="platform",
            line_index=0,
            raw_line="pod 'YCPlatformFoo', :path => '/tmp/YCPlatformFoo'",
            is_binary_pod=False,
        )
        with tempfile.TemporaryDirectory() as tmp:
            host = Path(tmp)
            podfile = host / "Podfile"
            podfile.write_text(ref.raw_line + "\n", encoding="utf-8")

            with mock.patch(
                "autopublish.scan_path_pods", return_value=[ref]
            ), mock.patch(
                "autopublish.is_git_repo", return_value=True
            ), mock.patch(
                "autopublish.current_branch", return_value="main"
            ), mock.patch(
                "autopublish.list_tags", return_value=["1.0.0"]
            ), mock.patch(
                "autopublish.diff_stat_since",
                return_value={
                    "files_changed": 1,
                    "insertions": 1,
                    "deletions": 0,
                    "paths": ["a.swift"],
                },
            ):
                plan = build_autopublish_plan(
                    host,
                    podfile=podfile,
                    line="middleschool",
                    names=None,
                    client=client,
                    host_version=None,
                    bump="minor",
                )

        pod = plan["pods"][0]
        self.assertEqual(pod["bump_level"], "minor")
        self.assertEqual(pod["tag"], "1.1.0")
        self.assertIn("强制", pod["bump_reason"])

    def test_platform_no_tag_uses_podspec_base_and_patch(self):
        """无 semver tag：base 取 podspec，强制 patch，且不 diff 空树。"""
        client = mock.MagicMock()
        with tempfile.TemporaryDirectory() as tmp:
            host = Path(tmp)
            pod_root = host / "YCPlatformNoTag"
            pod_root.mkdir()
            (pod_root / "YCPlatformNoTag.podspec").write_text(
                'Pod::Spec.new do |s|\n  s.version = "3.2.1"\nend\n',
                encoding="utf-8",
            )
            ref = LocalPodRef(
                name="YCPlatformNoTag",
                path=str(pod_root),
                kind="platform",
                line_index=0,
                raw_line=(
                    "pod 'YCPlatformNoTag', :path => '{0}'".format(pod_root)
                ),
                is_binary_pod=False,
            )
            podfile = host / "Podfile"
            podfile.write_text(ref.raw_line + "\n", encoding="utf-8")

            with mock.patch(
                "autopublish.scan_path_pods", return_value=[ref]
            ), mock.patch(
                "autopublish.is_git_repo", return_value=True
            ), mock.patch(
                "autopublish.current_branch", return_value="main"
            ), mock.patch(
                "autopublish.list_tags", return_value=[]
            ), mock.patch(
                "autopublish.diff_stat_since"
            ) as diff_mock:
                plan = build_autopublish_plan(
                    host,
                    podfile=podfile,
                    line="middleschool",
                    names=None,
                    client=client,
                    host_version=None,
                )
                diff_mock.assert_not_called()

        pod = plan["pods"][0]
        self.assertEqual(pod["status"], "planned")
        self.assertEqual(pod["tag"], "3.2.2")
        self.assertEqual(pod["bump_level"], "patch")
        self.assertIn("无上一 tag", pod["bump_reason"])
        self.assertIn("强制发版", pod["bump_reason"])

    def test_business_uses_local_and_remote_tag_union(self):
        client = mock.MagicMock()
        ref = LocalPodRef(
            name="YCH5PlusPlugin",
            path="/tmp/YCH5PlusPlugin",
            kind="business",
            line_index=1,
            raw_line="pod 'YCH5PlusPlugin', :path => '/tmp/YCH5PlusPlugin'",
            is_binary_pod=False,
        )
        with tempfile.TemporaryDirectory() as tmp:
            host = Path(tmp)
            podfile = host / "Podfile"
            podfile.write_text(ref.raw_line + "\n", encoding="utf-8")

            with mock.patch(
                "autopublish.scan_path_pods", return_value=[ref]
            ), mock.patch(
                "autopublish.is_git_repo", return_value=True
            ), mock.patch(
                "autopublish.current_branch", return_value="master"
            ), mock.patch(
                "autopublish.list_tags_including_remote",
                return_value=["7.114.0.1", "7.114.0.5"],
            ) as tags_mock:
                plan = build_autopublish_plan(
                    host,
                    podfile=podfile,
                    line="middleschool",
                    names=["YCH5PlusPlugin"],
                    client=client,
                    host_version="7.114.0",
                )
                tags_mock.assert_called_once_with(Path("/tmp/YCH5PlusPlugin"))

        self.assertEqual(plan["pods"][0]["tag"], "7.114.0.6")

    def test_business_with_semver_history_bumps_minor(self):
        client = mock.MagicMock()
        ref = LocalPodRef(
            name="ZeusPlayer",
            path="/tmp/ZeusPlayer",
            kind="business",
            line_index=1,
            raw_line="pod 'ZeusPlayer', :path => '/tmp/ZeusPlayer'",
            is_binary_pod=False,
        )
        with tempfile.TemporaryDirectory() as tmp:
            host = Path(tmp)
            podfile = host / "Podfile"
            podfile.write_text(ref.raw_line + "\n", encoding="utf-8")

            with mock.patch(
                "autopublish.scan_path_pods", return_value=[ref]
            ), mock.patch(
                "autopublish.is_git_repo", return_value=True
            ), mock.patch(
                "autopublish.current_branch", return_value="feature/aisr"
            ), mock.patch(
                "autopublish.list_tags_including_remote",
                return_value=[
                    "2.52.0",
                    "2.53.0",
                    "2.54.0",
                    "2.54.1",
                    "7.115.0.1",
                ],
            ):
                plan = build_autopublish_plan(
                    host,
                    podfile=podfile,
                    line="middleschool",
                    names=["ZeusPlayer"],
                    client=client,
                    host_version="7.115.0",
                )

        pod = plan["pods"][0]
        self.assertEqual(pod["tag"], "2.55.0")
        self.assertEqual(pod["bump_level"], "minor")
        self.assertIn("历史 Tag 采用三段式", pod["bump_reason"])

    def test_execute_feature_branch_tags_current_without_merge(self):
        client = mock.MagicMock()
        pod = {
            "name": "YCPlatformFoo",
            "kind": "platform",
            "path": "/tmp/YCPlatformFoo",
            "branch_action": "direct_tag",
            "tag": "1.0.1",
            "bump_level": "patch",
            "bump_reason": "planned",
            "publish_branch": "feature/aisr",
            "podfile_rewrite": "pod 'YCPlatformFoo', '1.0.1'",
            "status": "planned",
            "error": None,
        }

        with mock.patch(
            "autopublish.commit_all_if_dirty", return_value=True
        ), mock.patch(
            "autopublish.current_branch", return_value="feature/aisr"
        ), mock.patch(
            "autopublish.list_tags", return_value=["1.0.0"]
        ), mock.patch(
            "autopublish._resolve_platform_bump",
            return_value=("1.0.0", "patch", "功能分支发版"),
        ), mock.patch(
            "autopublish._local_bump_podspec", return_value=True
        ), mock.patch(
            "autopublish._git_push"
        ), mock.patch(
            "autopublish.build_publish_plan", return_value={"actions": []}
        ) as publish_plan, mock.patch(
            "autopublish.execute_publish"
        ):
            result = execute_one_pod(
                client,
                {},
                pod,
                line="middleschool",
            )

        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["publish_branch"], "feature/aisr")
        self.assertEqual(result["branch_action"], "direct_tag")
        publish_plan.assert_called_once_with(
            client,
            {},
            name="YCPlatformFoo",
            branch="feature/aisr",
            tag="1.0.1",
            line="middleschool",
            project_id=None,
        )


if __name__ == "__main__":
    unittest.main()
