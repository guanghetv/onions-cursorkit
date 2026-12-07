"""HTML report rendering. It does not launch an agent."""

from __future__ import annotations

import unittest

from packaging.evals.rule_inject.report_html import render_html


class ReportHtmlTests(unittest.TestCase):
    def test_page_shows_verdict_rules_and_escapes_commands(self) -> None:
        page = render_html(
            {
                "agent": "codex",
                "plugin": "frontend",
                "pluginDir": "/tmp/plugin",
                "stamp": "2026-12-07 16:52",
                "install": "installed",
                "verdict": "pass",
                "passed": 1,
                "total": 1,
                "steps": [
                    {
                        "id": "read-tsx",
                        "title": "读取 src/App.tsx",
                        "status": "pass",
                        "reason": "",
                        "tools": [],
                        "sessionId": "session-1",
                        "prompt": "读取 src/App.tsx",
                        "read": "src/App.tsx",
                        "always": ["commit-rule"],
                        "toolExpected": ["user-optimization-refactor"],
                        "commands": ["head -n 1 src/App.tsx <script>"],
                        "events": [
                            {
                                "event": "PostToolUse",
                                "path": "src/App.tsx",
                                "injected": ["user-optimization-refactor"],
                            }
                        ],
                    }
                ],
            }
        )
        self.assertIn("通过", page)
        self.assertIn("user-optimization-refactor", page)
        self.assertIn("src/App.tsx", page)
        self.assertIn("&lt;script&gt;", page)
        self.assertNotIn("<script>", page)


if __name__ == "__main__":
    unittest.main()
