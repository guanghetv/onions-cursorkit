"""Parse Codex exec JSONL and explain a missing rule-injection trace.

These helpers do not launch Codex. The live driver lives in run.py.
"""

from __future__ import annotations

import json

_SKIP_ITEM_TYPES = {
    "agent_message",
    "user_message",
    "reasoning",
    "message",
    "error",
    "web_search",
}


def parse_jsonl(text: str) -> list[dict]:
    rows: list[dict] = []
    for line in text.splitlines():
        chunk = line.strip()
        if not chunk.startswith("{"):
            continue
        try:
            value = json.loads(chunk)
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict):
            rows.append(value)
    return rows


def session_id_from_events(events: list[dict]) -> str:
    for event in events:
        found = _session_id(event)
        if found:
            return found
    return ""


def tool_items(events: list[dict]) -> list[dict]:
    """Return tool or command payloads, leaving prompts and assistant text out."""
    found: list[dict] = []
    for event in events:
        item = event.get("item")
        if isinstance(item, dict) and item.get("type") not in _SKIP_ITEM_TYPES:
            found.append(item)
        msg = event.get("msg")
        if isinstance(msg, dict) and _looks_like_tool(msg):
            found.append(msg)
        payload = event.get("payload")
        if isinstance(payload, dict) and _looks_like_tool(payload):
            found.append(payload)
    return found


def explain_grade(graded: dict, events: list[dict], read: str | None) -> dict:
    """Keep a trace pass. Name a hook or matcher gap when the trace is empty."""
    status = graded.get("status")
    if status == "pass":
        return graded
    if status == "fail" and graded.get("reason") == "没有 SessionStart trace":
        return {
            **graded,
            "status": "hooks-not-executed",
            "reason": "Codex 进程已结束，但钩子没有写下 SessionStart trace",
        }
    if status != "no-tool" or not read:
        return graded
    items = [item for item in tool_items(events) if _mentions_path(item, read)]
    if not items:
        return graded
    names = sorted({str(item.get("type") or item.get("tool_name") or item.get("name") or "") for item in items})
    return {
        "status": "matcher-miss",
        "reason": f"Codex 读取了 {read}，但 PostToolUse matcher Read|Edit|Write|Bash 没有触发钩子",
        "tools": [name for name in names if name],
    }


def _session_id(value: object, depth: int = 0) -> str:
    if depth > 5 or not isinstance(value, dict):
        return ""
    for key in ("thread_id", "threadId", "session_id", "sessionId", "conversation_id"):
        found = value.get(key)
        if isinstance(found, str) and found:
            return found
    for nested in value.values():
        if isinstance(nested, dict):
            found = _session_id(nested, depth + 1)
            if found:
                return found
    return ""


def _looks_like_tool(value: dict) -> bool:
    kind = str(value.get("type") or "")
    if kind in _SKIP_ITEM_TYPES:
        return False
    markers = ("tool", "command", "exec", "patch", "read", "file")
    blob = kind.lower()
    return any(marker in blob for marker in markers) or "command" in value or "tool_name" in value


def _mentions_path(value: dict, read: str) -> bool:
    want = read.replace("\\", "/")
    try:
        blob = json.dumps(value, ensure_ascii=False)
    except TypeError:
        return False
    return want in blob.replace("\\", "/")
