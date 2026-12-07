"""Grade ONION_RULES_TRACE jsonl against rendered rule files."""

from __future__ import annotations

from pathlib import Path


def same_file(traced: str, expected: str) -> bool:
    norm = traced.replace("\\", "/").removeprefix("./")
    want = expected.replace("\\", "/")
    return norm == want or norm.endswith("/" + want)


def grade_trace(
    events: list[dict],
    *,
    always_ids: set[str],
    scoped_ids: set[str],
    read: str | None,
    repeat: bool,
) -> dict:
    """Return a result dict with status pass, fail, no-tool, or unexpected-tool."""
    starts = [event for event in events if "path" not in event]
    tools = [event for event in events if "path" in event]
    if not starts:
        return {"status": "fail", "reason": "没有 SessionStart trace"}
    for event in starts:
        got = set(event.get("injected") or [])
        if got != always_ids:
            return {
                "status": "fail",
                "reason": "SessionStart 注入的规则与 alwaysApply 不一致",
                "expected": sorted(always_ids),
                "actual": sorted(got),
            }
    if read is None:
        if tools:
            return {
                "status": "unexpected-tool",
                "reason": "会话开始阶段调用了读文件工具",
                "paths": [event.get("path", "") for event in tools],
            }
        return {"status": "pass"}
    matching = [event for event in tools if same_file(str(event.get("path") or ""), read)]
    others = [event for event in tools if event not in matching]
    if others:
        return {
            "status": "unexpected-tool",
            "reason": f"读取了 {read} 以外的文件",
            "paths": [event.get("path", "") for event in others],
        }
    if not matching:
        return {"status": "no-tool", "reason": f"没有读到 {read}"}
    expected = set() if repeat else scoped_ids
    got = set(matching[-1].get("injected") or [])
    if got != expected:
        return {
            "status": "fail",
            "reason": f"读取 {read} 时注入的规则不符合预期",
            "expected": sorted(expected),
            "actual": sorted(got),
        }
    return {"status": "pass"}


def load_trace(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    import json

    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows
