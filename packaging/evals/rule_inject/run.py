#!/usr/bin/env python3
"""在本机用 Claude Code 无交互模式评测 frontend 规则注入。

判定依据是钩子写下的 ONION_RULES_TRACE，不是模型回复。
Claude CLI 不在 PATH 中时记 skipped；未登录或缺少密钥时记 no-credential。
默认这两种情况退出码为 0。加上 --require 后，它们和评测失败一样退出码为 2。

用法：
  python3 packaging/evals/rule_inject/run.py
  python3 packaging/evals/rule_inject/run.py --require
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from packaging.evals.rule_inject.grade import grade_trace, load_trace
from packaging.rules_inject import load_rendered_rules, scoped_rule_ids

EVAL_DIR = Path(__file__).resolve().parent
REPO_ROOT = _REPO_ROOT
CASES_PATH = EVAL_DIR / "cases.json"
FIXTURE = EVAL_DIR / "fixture"
RUNS = EVAL_DIR / ".runs"
AUTH_MARKERS = (
    "not logged",
    "please run /login",
    "/login",
    "api key",
    "unauthorized",
    "authentication",
    "401",
    "oauth",
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="评测 Claude Code 的规则注入")
    parser.add_argument(
        "--require",
        action="store_true",
        help="CLI 缺失或未登录时以失败退出",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=180,
        help="每一步 claude -p 的超时秒数",
    )
    args = parser.parse_args(argv)
    report = run_claude(timeout=args.timeout)
    RUNS.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = RUNS / stamp
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print(f"报告: {out / 'report.json'}")
    failed = [step for step in report["steps"] if step["status"] not in {"pass", "skipped", "no-credential"}]
    blocked = [step for step in report["steps"] if step["status"] in {"skipped", "no-credential"}]
    if failed or (args.require and blocked):
        return 2
    return 0


def run_claude(timeout: int) -> dict:
    plugin = REPO_ROOT / "claude-plugins" / "frontend"
    script = plugin / "scripts" / "onion-rules.js"
    rules_dir = plugin / "rules"
    spec = json.loads(CASES_PATH.read_text(encoding="utf-8"))
    report: dict = {
        "agent": "claude",
        "plugin": spec["plugin"],
        "pluginDir": str(plugin),
        "steps": [],
    }
    if shutil.which("claude") is None:
        report["steps"].append({"id": "preflight", "status": "skipped", "reason": "找不到 claude"})
        return report
    if not script.is_file() or "ONION_RULES_TRACE" not in script.read_text(encoding="utf-8"):
        report["steps"].append(
            {
                "id": "preflight",
                "status": "fail",
                "reason": "claude-plugins/frontend 的钩子脚本没有 trace；先执行 sync --agent claude",
            }
        )
        return report
    records = load_rendered_rules(rules_dir)
    always_ids = {record["id"] for record in records if record["alwaysApply"]}
    workspace = Path(tempfile.mkdtemp(prefix="onion-claude-eval-"))
    report["workspace"] = str(workspace)
    shutil.copytree(FIXTURE, workspace, dirs_exist_ok=True)
    session_id = ""
    try:
        for step in spec["steps"]:
            trace = workspace / ".onion-rules-trace.jsonl"
            trace.write_text("", encoding="utf-8")
            result = invoke_claude(
                workspace=workspace,
                plugin=plugin,
                prompt=step["prompt"],
                trace=trace,
                timeout=timeout,
                session_id=session_id if step.get("resume_previous") else "",
            )
            if result["status"] != "ran":
                report["steps"].append({"id": step["id"], **result})
                break
            session_id = result.get("sessionId") or session_id
            read = step.get("read")
            scoped = set(scoped_rule_ids(records, read)) if read else set()
            snapshot = workspace / "traces" / f"{step['id']}.jsonl"
            snapshot.parent.mkdir(parents=True, exist_ok=True)
            snapshot.write_text(trace.read_text(encoding="utf-8"), encoding="utf-8")
            graded = grade_trace(
                load_trace(snapshot),
                always_ids=always_ids,
                scoped_ids=scoped,
                read=read,
                repeat=bool(step.get("resume_previous")),
            )
            report["steps"].append(
                {
                    "id": step["id"],
                    "sessionId": session_id,
                    "trace": str(snapshot),
                    **graded,
                }
            )
            if graded["status"] != "pass":
                break
    finally:
        report["workspaceKept"] = str(workspace)
    return report


def invoke_claude(
    *,
    workspace: Path,
    plugin: Path,
    prompt: str,
    trace: Path,
    timeout: int,
    session_id: str,
) -> dict:
    command = [
        "claude",
        "-p",
        prompt,
        "--output-format",
        "json",
        "--permission-mode",
        "bypassPermissions",
        "--dangerously-skip-permissions",
        "--allowedTools",
        "Read",
        "--plugin-dir",
        str(plugin),
        "--append-system-prompt",
        "只能使用 Read 读取提示里点名的那一个文件。不要读取插件目录或工作区以外的文件。",
    ]
    if session_id:
        command.extend(["--resume", session_id])
    env = {**os.environ, "ONION_RULES_TRACE": str(trace)}
    try:
        completed = subprocess.run(
            command,
            cwd=workspace,
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        return {"status": "fail", "reason": f"claude 超时（{timeout}s）", "stderr": _tail(exc.stderr)}
    stdout = completed.stdout or ""
    stderr = completed.stderr or ""
    if completed.returncode != 0:
        blob = f"{stdout}\n{stderr}".lower()
        if any(marker in blob for marker in AUTH_MARKERS):
            return {"status": "no-credential", "reason": "Claude 未登录或缺少密钥", "stderr": _tail(stderr)}
        return {
            "status": "fail",
            "reason": f"claude 退出码 {completed.returncode}",
            "stderr": _tail(stderr or stdout),
        }
    try:
        payload = _parse_json(stdout)
    except json.JSONDecodeError:
        return {"status": "fail", "reason": "claude 没有输出 JSON", "stdout": _tail(stdout)}
    found = _session_id(payload)
    return {"status": "ran", "sessionId": found, "stdout": _tail(stdout)}


def _parse_json(stdout: str) -> dict:
    text = stdout.strip()
    try:
        value = json.loads(text)
    except json.JSONDecodeError:
        start = text.rfind("\n{")
        chunk = text[start + 1 :] if start >= 0 else text[text.find("{") : text.rfind("}") + 1]
        value = json.loads(chunk)
    if not isinstance(value, dict):
        raise json.JSONDecodeError("object required", text, 0)
    return value


def _session_id(payload: dict) -> str:
    for key in ("session_id", "sessionId"):
        value = payload.get(key)
        if isinstance(value, str) and value:
            return value
    for key in ("session", "result"):
        nested = payload.get(key)
        if isinstance(nested, dict):
            found = _session_id(nested)
            if found:
                return found
    return ""


def _tail(text: object, limit: int = 2000) -> str:
    raw = text if isinstance(text, str) else ""
    if isinstance(text, bytes):
        raw = text.decode("utf-8", errors="replace")
    return raw[-limit:]


if __name__ == "__main__":
    sys.exit(main())
