"""Tests for multi-agent packaging."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from packaging.core import (
    MARKETPLACE_PATH,
    cursor_rule_globs,
    cursor_rule_to_claude_rule,
    cursor_rule_to_instruction_markdown,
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

    def test_cursor_rule_to_claude_rule_paths(self) -> None:
        content = (
            "---\n"
            "description: Go 代码风格规范（格式化、命名、注释、导入）\n"
            'globs: "**/*.go"\n'
            "alwaysApply: false\n"
            "---\n\n"
            "# Go 代码风格规范\n"
        )
        out = cursor_rule_to_claude_rule(content)
        self.assertTrue(out.startswith("---\npaths:\n"))
        self.assertIn('  - "**/*.go"\n', out)
        self.assertNotIn("alwaysApply", out)
        self.assertNotIn("globs:", out)
        self.assertIn("# Go 代码风格规范\n", out)

    def test_cursor_rule_to_claude_rule_always_apply_drops_globs(self) -> None:
        content = (
            "---\n"
            "description: 文档正文使用中文\n"
            'globs: "**/*.md"\n'
            "alwaysApply: true\n"
            "---\n\n"
            "# 文档语言规范\n"
        )
        out = cursor_rule_to_claude_rule(content)
        self.assertFalse(out.startswith("---"))
        self.assertNotIn("paths:", out)
        self.assertEqual(out, "# 文档语言规范\n")

    def test_cursor_rule_to_claude_rule_yaml_globs(self) -> None:
        content = (
            "---\n"
            "description: monorepo\n"
            "globs:\n"
            '  - "pnpm-workspace.yaml"\n'
            '  - "**/turbo.json"\n'
            "alwaysApply: false\n"
            "---\n\n"
            "# Monorepo\n"
        )
        out = cursor_rule_to_claude_rule(content)
        self.assertIn('  - "pnpm-workspace.yaml"\n', out)
        self.assertIn('  - "**/turbo.json"\n', out)
        self.assertTrue(out.endswith("# Monorepo\n"))

    def test_cursor_rule_to_instruction_markdown(self) -> None:
        scoped = cursor_rule_to_instruction_markdown(
            "---\n"
            "description: style\n"
            'globs: "**/*.go, **/Makefile"\n'
            "alwaysApply: false\n"
            "---\n\n"
            "# Go 代码风格规范\n"
        )
        self.assertTrue(scoped.startswith("<!-- paths: **/*.go, **/Makefile -->\n"))
        self.assertIn("# Go 代码风格规范\n", scoped)
        self.assertNotIn("alwaysApply", scoped)
        always = cursor_rule_to_instruction_markdown(
            "---\n"
            "description: docs\n"
            'globs: "**/*.md"\n'
            "alwaysApply: true\n"
            "---\n\n"
            "# 文档语言规范\n"
        )
        self.assertEqual(always, "# 文档语言规范\n")

    def test_opencode_rules_are_skills(self) -> None:
        sync(agent="opencode", plugin="backend")
        sync(agent="opencode", plugin="frontend")
        errors = check(agent="opencode", plugin="backend")
        errors.extend(check(agent="opencode", plugin="frontend"))
        self.assertEqual(errors, [], msg="\n".join(errors))
        self.assertTrue(
            Path("opencode-plugins/backend/skills/go-coding-style/SKILL.md").is_file()
        )
        self.assertTrue(
            Path(
                "opencode-plugins/backend/skills/security-compliance/SKILL.md"
            ).is_file()
        )
        self.assertFalse(Path("opencode-plugins/backend/opencode.json").exists())
        self.assertFalse(Path("opencode-plugins/backend/rules").exists())
        self.assertFalse(
            Path("opencode-plugins/backend/plugins/onion-rules").exists()
        )
        sync(agent="pi", plugin="frontend")
        sync(agent="gemini", plugin="frontend")
        self.assertTrue(
            Path("pi-plugins/frontend/skills/commit-rule/SKILL.md").is_file()
        )
        self.assertFalse(Path("pi-plugins/frontend/rules").exists())
        self.assertFalse(Path("pi-plugins/frontend/extensions").exists())
        self.assertTrue(
            Path("gemini-plugins/frontend/skills/commit-rule/SKILL.md").is_file()
        )
        self.assertFalse(Path("gemini-plugins/frontend/rules").exists())
        self.assertFalse(Path("gemini-plugins/frontend/hooks").exists())

    def test_claude_rules_are_skills(self) -> None:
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
        sync(agent="claude", plugin="frontend")
        sync(agent="claude", plugin="common")
        self.assertFalse(Path("claude-plugins/backend/.claude/rules").exists())
        self.assertTrue(
            Path("claude-plugins/backend/skills/go-coding-style/SKILL.md").is_file()
        )
        self.assertTrue(
            Path("claude-plugins/backend/skills/backend-rule-eval/SKILL.md").is_file()
        )
        self.assertFalse(Path("claude-plugins/backend/rules").exists())
        self.assertFalse(Path("claude-plugins/backend/hooks").exists())
        self.assertFalse(
            Path("claude-plugins/backend/scripts/onion-rules.js").exists()
        )
        self.assertTrue(
            Path(
                "claude-plugins/backend/skills/engineering-conventions/SKILL.md"
            ).is_file()
        )
        self.assertTrue(
            Path("claude-plugins/frontend/skills/commit-rule/SKILL.md").is_file()
        )
        self.assertTrue(
            Path("claude-plugins/common/skills/doc-writing-zh/SKILL.md").is_file()
        )
        split_errors = check(agent="claude", plugin="backend")
        split_errors.extend(check(agent="claude", plugin="frontend"))
        split_errors.extend(check(agent="claude", plugin="common"))
        self.assertEqual(split_errors, [], msg="\n".join(split_errors))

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
        self.assertTrue(
            Path("pi-plugins/backend/skills/go-coding-style/SKILL.md").is_file()
        )
        self.assertTrue(
            Path("gemini-plugins/backend/skills/go-coding-style/SKILL.md").is_file()
        )
        self.assertTrue(
            Path("pi-plugins/backend/skills/backend-rule-eval/SKILL.md").is_file()
        )
        self.assertFalse(Path("pi-plugins/backend/AGENTS.md").exists())
        self.assertFalse(Path("pi-plugins/backend/rules").exists())
        self.assertFalse(Path("pi-plugins/backend/extensions").exists())
        pi_pkg = json.loads(
            Path("pi-plugins/backend/package.json").read_text(encoding="utf-8")
        )
        self.assertNotIn("rules", pi_pkg)
        self.assertNotIn("extensions", pi_pkg["pi"])
        self.assertTrue(
            Path("pi-plugins/backend/skills/security-compliance/SKILL.md").is_file()
        )
        self.assertFalse(Path("gemini-plugins/backend/rules").exists())
        self.assertFalse(Path("gemini-plugins/backend/hooks").exists())
        self.assertFalse(
            Path("gemini-plugins/backend/scripts/onion-rules.js").exists()
        )
        self.assertFalse(Path("gemini-plugins/backend/GEMINI.md").exists())
        extension = json.loads(
            Path("gemini-plugins/backend/gemini-extension.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertNotIn("contextFileName", extension)

    def test_brace_globs_stay_one_pattern(self) -> None:
        braced = cursor_rule_globs(
            '---\nglobs: "**/*.{vue,ts,tsx,jsx}, **/package.json"\n---\n\n# x\n'
        )
        self.assertEqual(braced, ["**/*.{vue,ts,tsx,jsx}", "**/package.json"])
        rule = Path("plugins/frontend/rules/user-optimization-refactor.mdc").read_text(
            encoding="utf-8"
        )
        self.assertEqual(
            cursor_rule_globs(rule),
            ["**/*.{vue,ts,tsx,jsx}"],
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

    def test_skill_rules_generate_common_mdc(self) -> None:
        sync(agent="claude", plugin="common")
        doc = Path("plugins/common/rules/doc-writing-zh.mdc").read_text(encoding="utf-8")
        self.assertIn('globs: "**/*.md"', doc)
        self.assertIn("alwaysApply: true", doc)
        self.assertIn("由 skills/doc-writing-zh/SKILL.md 生成", doc)
        self.assertIn("# 文档语言规范", doc)
        self.assertNotIn("本插件通过 marketplace 安装时", doc)

    def test_skill_rules_drift_fails_check(self) -> None:
        sync(agent="claude", plugin="common")
        path = Path("plugins/common/rules/doc-writing-zh.mdc")
        original = path.read_text(encoding="utf-8")
        try:
            path.write_text(original + "\n<!-- drift -->\n", encoding="utf-8")
            errors = check(agent="claude", plugin="common")
            self.assertTrue(
                any("doc-writing-zh.mdc" in err and "drifts" in err for err in errors),
                msg="\n".join(errors),
            )
        finally:
            path.write_text(original, encoding="utf-8")

    def test_dev_workflow_rule_body_is_gate_only(self) -> None:
        sync(agent="claude", plugin="be-specflow")
        rule = Path("plugins/be-specflow/rules/dev-workflow.mdc").read_text(
            encoding="utf-8"
        )
        self.assertIn("references/always.md", rule)
        self.assertIn("写入门禁", rule)
        self.assertNotIn("OpenSpec + Superpowers 强制纪律", rule)

    def test_skills_sh_covers_plugin_skills(self) -> None:
        sync(agent="claude", plugin="common")
        data = json.loads(Path("skills.sh.json").read_text(encoding="utf-8"))
        paths = data["paths"]
        self.assertIn("./plugins/common/skills", paths)
        self.assertIn("./plugins/backend/skills", paths)
        self.assertIn("./plugins/native/Android/skills", paths)
        self.assertIn("./plugins/native/iOS/skills", paths)
        self.assertIn("./plugins/native/Harmony/skills", paths)

    def test_agent_plugins_does_not_fold_rules(self) -> None:
        sync(agent="agent-plugins", plugin="backend")
        self.assertFalse(
            Path("agent-plugins/backend/skills/rule-security-compliance").exists()
        )
        self.assertTrue(
            Path("agent-plugins/backend/skills/security-compliance/SKILL.md").is_file()
        )
        errors = check(agent="agent-plugins", plugin="backend")
        self.assertEqual(errors, [], msg="\n".join(errors))


if __name__ == "__main__":
    unittest.main()
