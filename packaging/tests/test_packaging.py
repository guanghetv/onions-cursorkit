"""Tests for multi-agent packaging."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from packaging.core import (
    MARKETPLACE_PATH,
    make_source_lock,
    markdown_command_to_toml,
    validate_cursor_isolation,
)
from packaging.project import check, sync


class PackagingTests(unittest.TestCase):
    def test_marketplace_readable(self) -> None:
        data = json.loads(MARKETPLACE_PATH.read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(data["plugins"]), 10)

    def test_cursor_isolation_clean(self) -> None:
        self.assertEqual(validate_cursor_isolation(), [])

    def test_source_lock_stable(self) -> None:
        first = make_source_lock("onion-sdd")
        second = make_source_lock("onion-sdd")
        self.assertEqual(first, second)
        self.assertIn("plugins/onion-sdd/", next(iter(first["files"])))

    def test_markdown_command_to_toml(self) -> None:
        content = "---\ndescription: Plan change\n---\n\nDo the plan.\n"
        toml = markdown_command_to_toml(content, "onsf-plan")
        self.assertIn('description = "Plan change"', toml)
        self.assertIn("Do the plan.", toml)

    def test_gemini_rejects_empty_command(self) -> None:
        with self.assertRaises(ValueError):
            markdown_command_to_toml("---\ndescription: x\n---\n\n", "empty")

    def test_onion_sdd_roundtrip(self) -> None:
        sync(agent="claude", plugin="onion-sdd")
        sync(agent="gemini", plugin="onion-sdd")
        errors = check(agent="claude", plugin="onion-sdd")
        errors.extend(check(agent="gemini", plugin="onion-sdd"))
        self.assertEqual(errors, [], msg="\n".join(errors))
        gemini_cmd = Path("gemini-plugins/onion-sdd/commands/onsf-plan.toml")
        self.assertTrue(gemini_cmd.is_file())
        self.assertIn("prompt", gemini_cmd.read_text(encoding="utf-8"))

    def test_claude_manifest_has_no_rules_field(self) -> None:
        sync(agent="claude", plugin="backend")
        manifest = json.loads(
            Path("claude-plugins/backend/.claude-plugin/plugin.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertNotIn("rules", manifest)
        self.assertNotIn("skills", manifest)  # default skills/ auto-discovered
        self.assertNotIn("commands", manifest)
        self.assertEqual(manifest.get("license"), "MIT")
        self.assertFalse(Path("claude-plugins/backend/rules").exists())
        self.assertTrue(
            Path("claude-plugins/backend/skills/go-coding-style/SKILL.md").is_file()
        )

    def test_claude_marketplace_parallel_to_cursor_at_repo_root(self) -> None:
        sync(agent="claude", plugin="backend")
        root_mp = Path(".claude-plugin/marketplace.json")
        self.assertTrue(root_mp.is_file())
        self.assertTrue(Path(".cursor-plugin/marketplace.json").is_file())
        data = json.loads(root_mp.read_text(encoding="utf-8"))
        backend = next(p for p in data["plugins"] if p["name"] == "backend")
        self.assertEqual(backend["source"], "./claude-plugins/backend")
        self.assertFalse(
            Path("claude-plugins/.claude-plugin/marketplace.json").exists()
        )

    def test_source_lock_lives_outside_package(self) -> None:
        sync(agent="pi", plugin="backend")
        sync(agent="gemini", plugin="backend")
        errors = check(agent="pi", plugin="backend")
        errors.extend(check(agent="gemini", plugin="backend"))
        self.assertEqual(errors, [], msg="\n".join(errors))
        self.assertTrue(Path("packaging/locks/pi/backend.json").is_file())
        self.assertFalse(Path("pi-plugins/backend/source-lock.json").exists())
        self.assertFalse(Path("gemini-plugins/backend/source-lock.json").exists())
        skill = Path("pi-plugins/backend/skills/go-coding-style/SKILL.md")
        self.assertTrue(skill.is_file())
        self.assertIn("name: go-coding-style", skill.read_text(encoding="utf-8"))
        self.assertTrue(
            Path("gemini-plugins/backend/skills/go-coding-style/SKILL.md").is_file()
        )

    def test_agent_plugins_package_layout(self) -> None:
        sync(agent="agent-plugins", plugin="backend")
        sync(agent="agent-plugins", plugin="fe-figma-flow")
        sync(agent="agent-plugins", plugin="frontend")
        sync(agent="agent-plugins", plugin="fe-onion-stack")
        errors = check(agent="agent-plugins", plugin="backend")
        errors.extend(check(agent="agent-plugins", plugin="fe-figma-flow"))
        errors.extend(check(agent="agent-plugins", plugin="frontend"))
        errors.extend(check(agent="agent-plugins", plugin="fe-onion-stack"))
        self.assertEqual(errors, [], msg="\n".join(errors))
        manifest = json.loads(
            Path("agent-plugins/backend/plugin.json").read_text(encoding="utf-8")
        )
        self.assertEqual(
            manifest["$schema"],
            "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json",
        )
        self.assertEqual(manifest["name"], "backend")
        self.assertFalse(Path("agent-plugins/backend/rules").exists())
        self.assertFalse(Path("agent-plugins/backend/commands").exists())
        self.assertTrue(
            Path("agent-plugins/backend/skills/go-coding-style/SKILL.md").is_file()
        )
        mcp = json.loads(
            Path("agent-plugins/fe-figma-flow/mcp.json").read_text(encoding="utf-8")
        )
        self.assertEqual(
            mcp["$schema"],
            "https://agent-plugins.org/schemas/1.0.0/mcp.schema.json",
        )
        servers = mcp["mcpServers"]
        self.assertEqual(servers["chrome-devtools"]["type"], "stdio")
        self.assertEqual(servers["figma-write-mcp"]["type"], "streamable-http")
        self.assertEqual(servers["figma-read-mcp"]["type"], "streamable-http")
        self.assertNotIn("env", servers["@guanghe-pub/yc-cdn-mcp-server"])
        self.assertTrue(
            Path("agent-plugins/frontend/skills/rerender-transitions/SKILL.md").is_file()
        )
        self.assertFalse(Path("agent-plugins/frontend/skills/user-optimization").exists())
        self.assertTrue(
            Path("agent-plugins/fe-onion-stack/skills/api-convention/SKILL.md").is_file()
        )
        self.assertFalse(Path("agent-plugins/fe-onion-stack/skills/axios-skill").exists())


if __name__ == "__main__":
    unittest.main()
