"""Grader tests for the Claude rule-injection eval. They do not launch Claude."""

from __future__ import annotations

import unittest

from packaging.evals.rule_inject.grade import grade_trace


class GradeTraceTests(unittest.TestCase):
    def test_start_rejects_scoped_rules_and_tool_use(self) -> None:
        always = {"commit-rule", "fe-engineering-baseline"}
        passed = grade_trace(
            [{"event": "SessionStart", "injected": sorted(always)}],
            always_ids=always,
            scoped_ids=set(),
            read=None,
            repeat=False,
        )
        self.assertEqual(passed["status"], "pass")
        leaked = grade_trace(
            [
                {
                    "event": "SessionStart",
                    "injected": ["commit-rule", "user-optimization-refactor"],
                }
            ],
            always_ids={"commit-rule"},
            scoped_ids=set(),
            read=None,
            repeat=False,
        )
        self.assertEqual(leaked["status"], "fail")

    def test_read_matches_scoped_ids_and_repeat_is_empty(self) -> None:
        always = {"commit-rule"}
        scoped = {"user-optimization-refactor", "fe-engineering-workspace-layout"}
        start = {"event": "SessionStart", "injected": ["commit-rule"]}
        first = grade_trace(
            [
                start,
                {
                    "event": "PostToolUse",
                    "path": "/tmp/ws/src/App.tsx",
                    "injected": sorted(scoped),
                },
            ],
            always_ids=always,
            scoped_ids=scoped,
            read="src/App.tsx",
            repeat=False,
        )
        self.assertEqual(first["status"], "pass")
        second = grade_trace(
            [start, {"event": "PostToolUse", "path": "src/App.tsx", "injected": []}],
            always_ids=always,
            scoped_ids=scoped,
            read="src/App.tsx",
            repeat=True,
        )
        self.assertEqual(second["status"], "pass")
        missing = grade_trace(
            [start],
            always_ids=always,
            scoped_ids=scoped,
            read="README.md",
            repeat=False,
        )
        self.assertEqual(missing["status"], "no-tool")


if __name__ == "__main__":
    unittest.main()
