"""Codex JSONL helpers. They do not launch Codex."""

from __future__ import annotations

import unittest

from packaging.evals.rule_inject.codex_run import (
    explain_grade,
    parse_jsonl,
    session_id_from_events,
)


class CodexRunTests(unittest.TestCase):
    def test_session_id_comes_from_thread_started(self) -> None:
        events = parse_jsonl(
            '\n'.join(
                [
                    '{"type":"thread.started","thread_id":"thread-1"}',
                    '{"type":"item.completed","item":{"type":"agent_message","text":"ok"}}',
                    "not-json",
                ]
            )
        )
        self.assertEqual(session_id_from_events(events), "thread-1")

    def test_shell_read_without_trace_is_matcher_miss(self) -> None:
        events = [
            {
                "type": "item.completed",
                "item": {
                    "type": "command_execution",
                    "command": "sed -n 1p README.md",
                },
            }
        ]
        graded = explain_grade(
            {"status": "no-tool", "reason": "没有读到 README.md"},
            events,
            "README.md",
        )
        self.assertEqual(graded["status"], "matcher-miss")
        self.assertEqual(graded["tools"], ["command_execution"])

    def test_prompt_text_alone_stays_no_tool(self) -> None:
        events = [
            {
                "type": "item.completed",
                "item": {"type": "agent_message", "text": "I did not open README.md"},
            }
        ]
        graded = explain_grade(
            {"status": "no-tool", "reason": "没有读到 README.md"},
            events,
            "README.md",
        )
        self.assertEqual(graded["status"], "no-tool")

    def test_missing_session_start_is_hooks_not_executed(self) -> None:
        graded = explain_grade(
            {"status": "fail", "reason": "没有 SessionStart trace"},
            [{"type": "thread.started", "thread_id": "thread-1"}],
            None,
        )
        self.assertEqual(graded["status"], "hooks-not-executed")


if __name__ == "__main__":
    unittest.main()
