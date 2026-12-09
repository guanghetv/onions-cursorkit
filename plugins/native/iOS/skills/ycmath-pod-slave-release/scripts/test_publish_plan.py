#!/usr/bin/env python3
"""publish 计划逻辑单测：mock GitLabClient，不打真实 API。"""

from __future__ import annotations

import unittest
from unittest import mock

from line_config import load_lines_config
from publish import PublishError, build_publish_plan, execute_publish


SAMPLE_PODSPEC = """
Pod::Spec.new do |s|
  s.name = "YCFoo"
  s.version = "1.0.0"
  s.summary = "x"
end
"""

SAMPLE_PODSPEC_MATCHED = """
Pod::Spec.new do |s|
  s.name = "YCFoo"
  s.version = "1.2.3"
  s.summary = "x"
end
"""


def _mock_client(
    *,
    podspec: str = SAMPLE_PODSPEC,
    specs_exists: bool = False,
    project: dict = None,
):
    client = mock.MagicMock()
    client.get_raw_file.return_value = podspec
    client.file_exists.return_value = specs_exists
    client.find_project_in_groups.return_value = project if project is not None else {
        "id": 42,
        "name": "YCFoo",
        "path": "YCFoo",
    }
    return client


class TestBuildPublishPlan(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = load_lines_config()

    def test_plan_needs_update_and_actions(self):
        client = _mock_client()
        plan = build_publish_plan(
            client,
            self.config,
            name="YCFoo",
            branch="develop",
            tag="1.2.3",
            line="middleschool",
            project_id=None,
        )
        self.assertEqual(plan["line"], "middleschool")
        self.assertEqual(plan["pod_name"], "YCFoo")
        self.assertEqual(plan["project_id"], 42)
        self.assertEqual(plan["branch"], "develop")
        self.assertEqual(plan["tag"], "1.2.3")
        self.assertEqual(plan["specs_project_id"], 175)
        self.assertTrue(plan["podspec_needs_update"])
        self.assertEqual(plan["specs_path"], "YCFoo/1.2.3/YCFoo.podspec")
        self.assertEqual(
            plan["actions"], ["update_podspec", "create_tag", "push_specs"]
        )
        self.assertIn('s.version = "1.2.3"', plan["podspec_content"])
        client.get_raw_file.assert_called_with(42, "YCFoo.podspec", "develop")
        client.file_exists.assert_called_with(
            175, "YCFoo/1.2.3/YCFoo.podspec", "master"
        )

    def test_plan_already_matched_skips_update_action(self):
        client = _mock_client(podspec=SAMPLE_PODSPEC_MATCHED)
        plan = build_publish_plan(
            client,
            self.config,
            name="YCFoo",
            branch="develop",
            tag="1.2.3",
            line="middleschool",
            project_id=99,
        )
        self.assertEqual(plan["project_id"], 99)
        self.assertFalse(plan["podspec_needs_update"])
        self.assertEqual(plan["actions"], ["create_tag", "push_specs"])
        client.find_project_in_groups.assert_not_called()

    def test_alias_resolves_pod_name(self):
        client = _mock_client(
            project={"id": 7, "name": "YCVersionCheckComponent", "path": "YCVersionCheckComponent"}
        )
        plan = build_publish_plan(
            client,
            self.config,
            name="UpdateVersionComponent",
            branch="develop",
            tag="2.0.0",
            line="middleschool",
            project_id=None,
        )
        self.assertEqual(plan["pod_name"], "YCVersionCheckComponent")
        self.assertEqual(
            plan["specs_path"],
            "YCVersionCheckComponent/2.0.0/YCVersionCheckComponent.podspec",
        )
        client.find_project_in_groups.assert_called()
        args, _kwargs = client.find_project_in_groups.call_args
        self.assertEqual(args[1], "YCVersionCheckComponent")

    def test_platform_pod_uses_platform_specs(self):
        client = _mock_client(
            project={"id": 8, "name": "YCPlatformFoo", "path": "YCPlatformFoo"}
        )
        plan = build_publish_plan(
            client,
            self.config,
            name="YCPlatformFoo",
            branch="master",
            tag="1.0.0",
            line="middleschool",
            project_id=None,
        )
        self.assertEqual(plan["specs_project_id"], 1044)

    def test_specs_exists_raises(self):
        client = _mock_client(specs_exists=True)
        with self.assertRaises(PublishError) as ctx:
            build_publish_plan(
                client,
                self.config,
                name="YCFoo",
                branch="develop",
                tag="1.2.3",
                line="middleschool",
                project_id=1,
            )
        self.assertIn("specs", str(ctx.exception).lower())

    def test_project_not_found_raises(self):
        client = _mock_client(project=False)  # sentinel → override below
        client.find_project_in_groups.return_value = None
        with self.assertRaises(PublishError):
            build_publish_plan(
                client,
                self.config,
                name="YCMissing",
                branch="develop",
                tag="1.0.0",
                line="middleschool",
                project_id=None,
            )

    def test_unknown_line_raises(self):
        client = _mock_client()
        with self.assertRaises(ValueError):
            build_publish_plan(
                client,
                self.config,
                name="YCFoo",
                branch="develop",
                tag="1.0.0",
                line="unknown_line",
                project_id=1,
            )


class TestExecutePublish(unittest.TestCase):
    def test_execute_update_tag_and_specs(self):
        client = mock.MagicMock()
        plan = {
            "pod_name": "YCFoo",
            "project_id": 42,
            "branch": "develop",
            "tag": "1.2.3",
            "specs_project_id": 175,
            "podspec_needs_update": True,
            "specs_path": "YCFoo/1.2.3/YCFoo.podspec",
            "podspec_content": 's.version = "1.2.3"\n',
            "actions": ["update_podspec", "create_tag", "push_specs"],
        }
        execute_publish(client, plan)
        client.commit_actions.assert_any_call(
            42,
            "develop",
            mock.ANY,
            [
                {
                    "action": "update",
                    "file_path": "YCFoo.podspec",
                    "content": 's.version = "1.2.3"\n',
                }
            ],
        )
        client.create_tag.assert_called_once_with(42, "1.2.3", "develop")
        client.commit_actions.assert_any_call(
            175,
            "master",
            mock.ANY,
            [
                {
                    "action": "create",
                    "file_path": "YCFoo/1.2.3/YCFoo.podspec",
                    "content": 's.version = "1.2.3"\n',
                }
            ],
        )

    def test_execute_skips_podspec_update_when_not_needed(self):
        client = mock.MagicMock()
        plan = {
            "pod_name": "YCFoo",
            "project_id": 42,
            "branch": "develop",
            "tag": "1.2.3",
            "specs_project_id": 175,
            "podspec_needs_update": False,
            "specs_path": "YCFoo/1.2.3/YCFoo.podspec",
            "podspec_content": 's.version = "1.2.3"\n',
            "actions": ["create_tag", "push_specs"],
        }
        execute_publish(client, plan)
        # only specs commit
        self.assertEqual(client.commit_actions.call_count, 1)
        client.create_tag.assert_called_once()


if __name__ == "__main__":
    unittest.main()
