"""Tests for multi-agent packaging."""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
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
from packaging.rules_inject import load_rendered_rules, match_glob, scoped_rule_ids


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

    def test_opencode_rules_use_plugin_hooks(self) -> None:
        sync(agent="opencode", plugin="backend")
        sync(agent="opencode", plugin="frontend")
        errors = check(agent="opencode", plugin="backend")
        errors.extend(check(agent="opencode", plugin="frontend"))
        self.assertEqual(errors, [], msg="\n".join(errors))
        self.assertFalse(
            Path("opencode-plugins/backend/skills/go-coding-style").exists()
        )
        config = json.loads(
            Path("opencode-plugins/backend/opencode.json").read_text(encoding="utf-8")
        )
        self.assertEqual(config.get("plugins"), ["./plugins/onion-rules"])
        self.assertNotIn("instructions", config)
        self.assertFalse(Path("opencode-plugins/backend/rules/manifest.json").exists())
        style = Path("opencode-plugins/backend/rules/go-coding-style.md").read_text(
            encoding="utf-8"
        )
        security = Path(
            "opencode-plugins/backend/rules/security-compliance.md"
        ).read_text(encoding="utf-8")
        self.assertIn('globs:\n  - "**/*.go"\n', style)
        self.assertIn("alwaysApply: false\n", style)
        self.assertIn("# Go 代码风格规范\n", style)
        self.assertTrue(security.startswith("---\nalwaysApply: true\n---\n"))
        self.assertNotIn("globs:", security)
        plugin = Path(
            "opencode-plugins/backend/plugins/onion-rules/index.js"
        ).read_text(encoding="utf-8")
        self.assertIn('session.hook("context"', plugin)
        self.assertIn('tool.hook("execute.after"', plugin)
        sync(agent="pi", plugin="frontend")
        sync(agent="gemini", plugin="frontend")
        commit_rule = Path("pi-plugins/frontend/rules/commit-rule.md").read_text(
            encoding="utf-8"
        )
        self.assertTrue(commit_rule.startswith("---\nalwaysApply: true\n---\n"))
        self.assertNotIn("globs:", commit_rule)
        self.assertIn("# Commit 信息规范", commit_rule)
        self.assertNotIn("paths:", commit_rule)
        gemini_commit = Path(
            "gemini-plugins/frontend/rules/commit-rule.md"
        ).read_text(encoding="utf-8")
        self.assertTrue(gemini_commit.startswith("---\nalwaysApply: true\n---\n"))
        self.assertIn("# Commit 信息规范", gemini_commit)
        self.assertTrue(
            Path("gemini-plugins/frontend/hooks/hooks.json").is_file()
        )

    def test_claude_rules_use_hooks(self) -> None:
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
        self.assertFalse(Path("claude-plugins/backend/skills/go-coding-style").exists())
        self.assertTrue(
            Path("claude-plugins/backend/skills/backend-rule-eval/SKILL.md").is_file()
        )
        self.assertFalse(Path("claude-plugins/backend/rules/manifest.json").exists())
        style = Path("claude-plugins/backend/rules/go-coding-style.md").read_text(
            encoding="utf-8"
        )
        conventions = Path(
            "claude-plugins/backend/rules/engineering-conventions.md"
        ).read_text(encoding="utf-8")
        self.assertIn('globs:\n  - "**/*.go"\n', style)
        self.assertIn("alwaysApply: false\n", style)
        self.assertIn("# Go 代码风格规范\n", style)
        self.assertIn('  - "**/*.go"\n', conventions)
        self.assertIn('  - "**/Makefile"\n', conventions)
        self.assertIn('  - "**/.gitlab-ci.yml"\n', conventions)
        self.assertIn('  - "go.mod"\n', conventions)
        commit = Path("claude-plugins/frontend/rules/commit-rule.md").read_text(
            encoding="utf-8"
        )
        self.assertTrue(commit.startswith("---\nalwaysApply: true\n---\n"))
        self.assertNotIn("globs:", commit)
        doc = Path("claude-plugins/common/rules/doc-writing-zh.md").read_text(
            encoding="utf-8"
        )
        self.assertTrue(doc.startswith("---\nalwaysApply: true\n---\n"))
        hooks = json.loads(
            Path("claude-plugins/backend/hooks/hooks.json").read_text(encoding="utf-8")
        )
        self.assertIn("SessionStart", hooks["hooks"])
        self.assertIn("PostToolUse", hooks["hooks"])
        self.assertTrue(
            Path("claude-plugins/backend/scripts/onion-rules.js").is_file()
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
        self.assertFalse(Path("pi-plugins/backend/skills/go-coding-style").exists())
        self.assertFalse(Path("gemini-plugins/backend/skills/go-coding-style").exists())
        self.assertTrue(
            Path("pi-plugins/backend/skills/backend-rule-eval/SKILL.md").is_file()
        )
        self.assertFalse(Path("pi-plugins/backend/AGENTS.md").exists())
        style = Path("pi-plugins/backend/rules/go-coding-style.md").read_text(
            encoding="utf-8"
        )
        security = Path("pi-plugins/backend/rules/security-compliance.md").read_text(
            encoding="utf-8"
        )
        self.assertIn('globs:\n  - "**/*.go"\n', style)
        self.assertIn("alwaysApply: false\n", style)
        self.assertIn("# Go 代码风格规范\n", style)
        self.assertTrue(security.startswith("---\nalwaysApply: true\n---\n"))
        self.assertNotIn("globs:", security)
        self.assertFalse(Path("pi-plugins/backend/rules/manifest.json").exists())
        pi_pkg = json.loads(
            Path("pi-plugins/backend/package.json").read_text(encoding="utf-8")
        )
        self.assertNotIn("rules", pi_pkg)
        self.assertEqual(pi_pkg["pi"]["extensions"], ["./extensions/onion-rules.js"])
        gemini_style = Path(
            "gemini-plugins/backend/rules/go-coding-style.md"
        ).read_text(encoding="utf-8")
        self.assertIn('globs:\n  - "**/*.go"\n', gemini_style)
        self.assertFalse(Path("gemini-plugins/backend/rules/manifest.json").exists())
        self.assertFalse(Path("gemini-plugins/backend/GEMINI.md").exists())
        extension = json.loads(
            Path("gemini-plugins/backend/gemini-extension.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertNotIn("contextFileName", extension)
        gemini_hooks = json.loads(
            Path("gemini-plugins/backend/hooks/hooks.json").read_text(encoding="utf-8")
        )
        self.assertIn("SessionStart", gemini_hooks["hooks"])
        self.assertIn("AfterTool", gemini_hooks["hooks"])
        self.assertTrue(
            Path("gemini-plugins/backend/scripts/onion-rules.js").is_file()
        )

    def test_command_hook_injects_always_and_glob_rules(self) -> None:
        sync(agent="claude", plugin="backend")
        script = Path("claude-plugins/backend/scripts/onion-rules.js").resolve()
        with tempfile.TemporaryDirectory() as tmp:
            trace = Path(tmp) / "trace.jsonl"
            env = {
                **os.environ,
                "CLAUDE_PLUGIN_DATA": tmp,
                "ONION_RULES_TRACE": str(trace),
            }
            start = subprocess.run(
                ["node", str(script)],
                input=json.dumps(
                    {
                        "hook_event_name": "SessionStart",
                        "session_id": "t1",
                        "cwd": str(Path.cwd()),
                    }
                ),
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            self.assertEqual(start.returncode, 0, start.stderr)
            start_out = json.loads(start.stdout)
            always_text = start_out["hookSpecificOutput"]["additionalContext"]
            self.assertIn("# 安全合规规范", always_text)
            self.assertNotIn("# Go 代码风格规范", always_text)
            tool = subprocess.run(
                ["node", str(script)],
                input=json.dumps(
                    {
                        "hook_event_name": "PostToolUse",
                        "session_id": "t1",
                        "cwd": str(Path.cwd()),
                        "tool_name": "Read",
                        "tool_input": {
                            "file_path": str(Path("pkg/main.go").resolve())
                        },
                    }
                ),
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            self.assertEqual(tool.returncode, 0, tool.stderr)
            tool_out = json.loads(tool.stdout)
            scoped = tool_out["hookSpecificOutput"]["additionalContext"]
            self.assertIn("# Go 代码风格规范", scoped)
            again = subprocess.run(
                ["node", str(script)],
                input=json.dumps(
                    {
                        "hook_event_name": "PostToolUse",
                        "session_id": "t1",
                        "cwd": str(Path.cwd()),
                        "tool_name": "Read",
                        "tool_input": {
                            "file_path": str(Path("pkg/other.go").resolve())
                        },
                    }
                ),
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            self.assertEqual(again.returncode, 0, again.stderr)
            self.assertEqual(again.stdout.strip(), "{}")
            rows = [
                json.loads(line)
                for line in trace.read_text(encoding="utf-8").splitlines()
                if line.strip()
            ]
            self.assertEqual(rows[0]["event"], "SessionStart")
            self.assertIn("security-compliance", rows[0]["injected"])
            self.assertNotIn("go-coding-style", rows[0]["injected"])
            self.assertIn("go-coding-style", rows[1]["injected"])
            self.assertEqual(rows[2]["injected"], [])

    def test_command_hook_reads_bash_and_apply_patch_paths(self) -> None:
        sync(agent="claude", plugin="frontend")
        hooks = json.loads(
            Path("claude-plugins/frontend/hooks/hooks.json").read_text(encoding="utf-8")
        )
        self.assertEqual(
            hooks["hooks"]["PostToolUse"][0]["matcher"],
            "Read|Edit|Write|Bash",
        )
        script = Path("claude-plugins/frontend/scripts/onion-rules.js").resolve()
        cwd = Path.cwd()
        with tempfile.TemporaryDirectory() as tmp:
            env = {
                **os.environ,
                "CLAUDE_PLUGIN_DATA": tmp,
                "ONION_RULES_TRACE": str(Path(tmp) / "trace.jsonl"),
            }

            def run(session_id: str, command: str) -> tuple[str, list[str]]:
                trace = Path(tmp) / "trace.jsonl"
                trace.write_text("", encoding="utf-8")
                proc = subprocess.run(
                    ["node", str(script)],
                    input=json.dumps(
                        {
                            "hook_event_name": "PostToolUse",
                            "session_id": session_id,
                            "cwd": str(cwd),
                            "tool_name": "Bash",
                            "tool_input": {"command": command},
                        }
                    ),
                    capture_output=True,
                    text=True,
                    env=env,
                    check=False,
                )
                self.assertEqual(proc.returncode, 0, proc.stderr)
                rows = [
                    json.loads(line)
                    for line in trace.read_text(encoding="utf-8").splitlines()
                    if line.strip()
                ]
                return proc.stdout.strip(), [row["injected"] for row in rows]

            readme, readme_rows = run("bash-md", "head -n 1 README.md")
            self.assertEqual(readme, "{}")
            self.assertEqual(readme_rows, [[]])
            tsx, tsx_rows = run("bash-tsx", 'head -n 1 "src/App.tsx"')
            self.assertIn("fe-engineering-workspace-layout", tsx_rows[0])
            self.assertIn("user-optimization-new-feature", tsx_rows[0])
            self.assertIn("user-optimization-refactor", tsx_rows[0])
            self.assertIn("性能重构", tsx)
            again, again_rows = run("bash-tsx", "head -n 1 src/App.tsx")
            self.assertEqual(again, "{}")
            self.assertEqual(again_rows, [[]])
            url, url_rows = run(
                "bash-url",
                "curl https://example.com/src/App.tsx",
            )
            self.assertEqual(url, "{}")
            self.assertEqual(url_rows, [[]])
            patch, patch_rows = run(
                "patch-tsx",
                "*** Begin Patch\n*** Update File: src/App.tsx\n*** End Patch\n",
            )
            self.assertEqual(patch_rows, [tsx_rows[0]])
            self.assertIn("性能重构", patch)

    def test_pi_extension_injects_rules_by_cursor_globs(self) -> None:
        sync(agent="pi", plugin="backend")
        sync(agent="pi", plugin="fe-figma-flow")
        errors = check(agent="pi", plugin="backend")
        errors.extend(check(agent="pi", plugin="fe-figma-flow"))
        self.assertEqual(errors, [], msg="\n".join(errors))
        bare = json.loads(
            Path("pi-plugins/fe-figma-flow/package.json").read_text(encoding="utf-8")
        )
        self.assertNotIn("extensions", bare["pi"])
        self.assertFalse(Path("pi-plugins/fe-figma-flow/AGENTS.md").exists())
        self.assertFalse(Path("pi-plugins/fe-figma-flow/extensions").exists())
        extension = Path("pi-plugins/backend/extensions/onion-rules.js").resolve().as_uri()
        script = f"""
import {{ matchGlob }} from {json.dumps(extension)};
const cases = [
  ["src/a.go", "**/*.go", true],
  ["a.go", "**/*.go", true],
  ["README.md", "**/*.go", false],
  ["a/go.mod", "go.mod", true],
  ["internal/migrations/001.sql", "**/migrations/**", true],
  ["Makefile", "**/Makefile", true],
  [".gitlab-ci.yml", "**/.gitlab-ci.yml", true],
  ["src/App.tsx", "**/*.{{vue,ts,tsx,jsx}}", true],
  ["README.md", "**/*.{{vue,ts,tsx,jsx}}", false],
  ["src/App.tsx", "**/src/**", true],
];
for (const [filePath, pattern, expected] of cases) {{
  if (matchGlob(filePath, pattern) !== expected) {{
    console.error("mismatch", filePath, pattern, expected);
    process.exit(1);
  }}
}}
"""
        proc = subprocess.run(
            ["node", "--input-type=module", "-e", script],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)
        source = Path("pi-plugins/backend/extensions/onion-rules.js").read_text(
            encoding="utf-8"
        )
        self.assertIn('pi.on("before_agent_start"', source)
        self.assertIn('["read", "edit", "write"]', source)

    def test_brace_globs_stay_one_pattern(self) -> None:
        braced = cursor_rule_globs(
            '---\nglobs: "**/*.{vue,ts,tsx,jsx}, **/package.json"\n---\n\n# x\n'
        )
        self.assertEqual(braced, ["**/*.{vue,ts,tsx,jsx}", "**/package.json"])
        sync(agent="claude", plugin="frontend")
        rules = load_rendered_rules(Path("claude-plugins/frontend/rules"))
        by_id = {rule["id"]: rule for rule in rules}
        self.assertEqual(
            by_id["user-optimization-refactor"]["globs"],
            ["**/*.{vue,ts,tsx,jsx}"],
        )
        tsx = scoped_rule_ids(rules, "src/App.tsx")
        self.assertIn("user-optimization-refactor", tsx)
        self.assertIn("user-optimization-new-feature", tsx)
        self.assertIn("fe-engineering-workspace-layout", tsx)
        readme = scoped_rule_ids(rules, "README.md")
        self.assertNotIn("user-optimization-refactor", readme)
        self.assertNotIn("user-optimization-new-feature", readme)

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
