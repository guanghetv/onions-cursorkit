#!/usr/bin/env python3
"""在本机评测 frontend 规则注入。

判定依据是钩子写下的 ONION_RULES_TRACE，不是模型回复。
CLI 不在 PATH 中时记 skipped；未登录或缺少密钥时记 no-credential。
规则注入已改为 skill，本评测依赖的 onion-rules.js 不再生成。
Codex 进程结束但没有 SessionStart trace 时记 hooks-not-executed。
这些都不是 pass。默认 skipped 与 no-credential 退出码为 0。
加上 --require 后，它们和评测失败一样退出码为 2。

用法：
  python3 packaging/evals/rule_inject/run.py
  python3 packaging/evals/rule_inject/run.py --require
  python3 packaging/evals/rule_inject/run.py --agent codex --require

每次运行还会在同一目录写下 report.html。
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

from packaging.evals.rule_inject.codex_run import (
    explain_grade,
    parse_jsonl,
    session_id_from_events,
)
from packaging.evals.rule_inject.grade import grade_trace, load_trace
from packaging.evals.rule_inject.report_html import write_report_page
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
    parser = argparse.ArgumentParser(description="评测 frontend 插件的规则注入")
    parser.add_argument(
        "--agent",
        choices=("claude", "codex"),
        default="claude",
        help="claude 使用 claude -p；codex 在独立 CODEX_HOME 中加载同一份 claude-plugins/frontend",
    )
    parser.add_argument(
        "--require",
        action="store_true",
        help="CLI 缺失或未登录时以失败退出",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=180,
        help="每一步模型调用的超时秒数",
    )
    args = parser.parse_args(argv)
    report = run_claude(timeout=args.timeout) if args.agent == "claude" else run_codex(timeout=args.timeout)
    RUNS.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = RUNS / stamp
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    page = write_report_page(out / "report.html", report, stamp=stamp)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print(f"报告: {out / 'report.json'}")
    print(f"页面: {page}")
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


def run_codex(timeout: int) -> dict:
    plugin = REPO_ROOT / "claude-plugins" / "frontend"
    script = plugin / "scripts" / "onion-rules.js"
    rules_dir = plugin / "rules"
    spec = json.loads(CASES_PATH.read_text(encoding="utf-8"))
    report: dict = {
        "agent": "codex",
        "plugin": spec["plugin"],
        "pluginDir": str(plugin),
        "steps": [],
    }
    if shutil.which("codex") is None:
        report["steps"].append({"id": "preflight", "status": "skipped", "reason": "找不到 codex"})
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
    workspace = Path(tempfile.mkdtemp(prefix="onion-codex-eval-"))
    report["workspace"] = str(workspace)
    shutil.copytree(FIXTURE, workspace, dirs_exist_ok=True)
    codex_home = workspace / ".codex-home"
    codex_home.mkdir()
    auth_status = _copy_codex_auth(codex_home)
    if auth_status:
        report["auth"] = auth_status
    installed = _install_codex_plugin(codex_home)
    report["install"] = {key: installed[key] for key in ("status", "reason") if key in installed}
    if installed["status"] != "installed":
        report["steps"].append({"id": "preflight", **installed})
        report["workspaceKept"] = str(workspace)
        return report
    session_id = ""
    try:
        for step in spec["steps"]:
            trace = workspace / ".onion-rules-trace.jsonl"
            trace.write_text("", encoding="utf-8")
            result = invoke_codex(
                workspace=workspace,
                codex_home=codex_home,
                prompt=step["prompt"],
                trace=trace,
                timeout=timeout,
                session_id=session_id if step.get("resume_previous") else "",
            )
            if result["status"] != "ran":
                public = {key: value for key, value in result.items() if key != "events"}
                report["steps"].append({"id": step["id"], **public})
                break
            session_id = result.get("sessionId") or session_id
            read = step.get("read")
            scoped = set(scoped_rule_ids(records, read)) if read else set()
            snapshot = workspace / "traces" / f"{step['id']}.jsonl"
            snapshot.parent.mkdir(parents=True, exist_ok=True)
            snapshot.write_text(trace.read_text(encoding="utf-8"), encoding="utf-8")
            graded = explain_grade(
                grade_trace(
                    load_trace(snapshot),
                    always_ids=always_ids,
                    scoped_ids=scoped,
                    read=read,
                    repeat=bool(step.get("resume_previous")),
                ),
                result.get("events") or [],
                read,
            )
            report["steps"].append(
                {
                    "id": step["id"],
                    "sessionId": session_id,
                    "trace": str(snapshot),
                    "codexEvents": str(result.get("eventsPath") or ""),
                    **graded,
                }
            )
            if graded["status"] in {"fail", "no-credential", "skipped"}:
                break
    finally:
        report["workspaceKept"] = str(workspace)
    return report


def _copy_codex_auth(codex_home: Path) -> str:
    source_home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    auth = source_home / "auth.json"
    if not auth.is_file():
        return "missing-auth-file"
    shutil.copy2(auth, codex_home / "auth.json")
    return ""


def _install_codex_plugin(codex_home: Path) -> dict:
    env = {**os.environ, "CODEX_HOME": str(codex_home)}
    added = _codex_json(
        ["codex", "plugin", "marketplace", "add", str(REPO_ROOT), "--json"],
        env=env,
        cwd=codex_home,
        timeout=60,
    )
    if added["status"] != "ok":
        return {
            "status": added["status"] if added["status"] == "no-credential" else "fail",
            "reason": "无法把本仓库登记为 Codex marketplace",
            "stderr": added.get("stderr", ""),
        }
    installed = _codex_json(
        ["codex", "plugin", "add", "frontend@onions-plugins", "--json"],
        env=env,
        cwd=codex_home,
        timeout=60,
    )
    if installed["status"] != "ok":
        return {
            "status": installed["status"] if installed["status"] == "no-credential" else "fail",
            "reason": "无法安装 frontend@onions-plugins",
            "stderr": installed.get("stderr", ""),
        }
    hooks = list(codex_home.rglob("hooks.json"))
    if not any("onion-rules.js" in path.read_text(encoding="utf-8") for path in hooks if path.is_file()):
        return {"status": "fail", "reason": "已安装的插件里没有 onion-rules.js 钩子"}
    return {"status": "installed"}


def invoke_codex(
    *,
    workspace: Path,
    codex_home: Path,
    prompt: str,
    trace: Path,
    timeout: int,
    session_id: str,
) -> dict:
    command = [
        "codex",
        "exec",
        "--json",
        "--color",
        "never",
        "--skip-git-repo-check",
        "--dangerously-bypass-approvals-and-sandbox",
        "--dangerously-bypass-hook-trust",
        "-c",
        'shell_environment_policy.inherit="all"',
        "-C",
        str(workspace),
    ]
    if session_id:
        command.extend(["resume", session_id, prompt])
    else:
        command.append(prompt)
    env = {**os.environ, "CODEX_HOME": str(codex_home), "ONION_RULES_TRACE": str(trace)}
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
        return {"status": "fail", "reason": f"codex 超时（{timeout}s）", "stderr": _tail(exc.stderr)}
    stdout = completed.stdout or ""
    stderr = completed.stderr or ""
    events = parse_jsonl(stdout)
    events_path = workspace / "codex-events" / f"{trace.stat().st_mtime_ns}.jsonl"
    events_path.parent.mkdir(parents=True, exist_ok=True)
    events_path.write_text(stdout, encoding="utf-8")
    if completed.returncode != 0:
        blob = f"{stdout}\n{stderr}".lower()
        if any(marker in blob for marker in AUTH_MARKERS):
            return {
                "status": "no-credential",
                "reason": "Codex 未登录或缺少密钥",
                "stderr": _tail(stderr or stdout),
                "events": events,
                "eventsPath": str(events_path),
            }
        return {
            "status": "fail",
            "reason": f"codex 退出码 {completed.returncode}",
            "stderr": _tail(stderr or stdout),
            "events": events,
            "eventsPath": str(events_path),
        }
    return {
        "status": "ran",
        "sessionId": session_id_from_events(events),
        "events": events,
        "eventsPath": str(events_path),
        "stdout": _tail(stdout),
    }


def _codex_json(command: list[str], *, env: dict[str, str], cwd: Path, timeout: int) -> dict:
    try:
        completed = subprocess.run(
            command,
            cwd=cwd,
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        return {"status": "fail", "stderr": _tail(exc.stderr)}
    if completed.returncode != 0:
        blob = f"{completed.stdout}\n{completed.stderr}".lower()
        if any(marker in blob for marker in AUTH_MARKERS):
            return {"status": "no-credential", "stderr": _tail(completed.stderr or completed.stdout)}
        return {"status": "fail", "stderr": _tail(completed.stderr or completed.stdout)}
    return {"status": "ok", "stdout": completed.stdout}


def _tail(text: object, limit: int = 2000) -> str:
    raw = text if isinstance(text, str) else ""
    if isinstance(text, bytes):
        raw = text.decode("utf-8", errors="replace")
    return raw[-limit:]


if __name__ == "__main__":
    sys.exit(main())
