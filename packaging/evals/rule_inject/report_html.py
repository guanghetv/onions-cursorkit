"""Render a rule-injection eval report as one self-contained HTML page."""

from __future__ import annotations

import html
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from packaging.evals.rule_inject.codex_run import tool_items
from packaging.rules_inject import load_rendered_rules, scoped_rule_ids

EVAL_DIR = Path(__file__).resolve().parent
CASES_PATH = EVAL_DIR / "cases.json"

STATUS_LABEL = {
    "pass": "通过",
    "fail": "未通过",
    "matcher-miss": "未触发钩子",
    "no-tool": "没有读文件",
    "unexpected-tool": "读了其他文件",
    "hooks-not-executed": "钩子未执行",
    "skipped": "跳过",
    "no-credential": "未登录",
}
STEP_TITLE = {
    "start": "会话开始",
    "read-md": "读取 README.md",
    "read-tsx": "读取 src/App.tsx",
    "read-tsx-again": "同一会话再次读取",
}
OK_STATUS = {"pass", "skipped", "no-credential"}


def write_report_page(path: Path, report: dict, *, stamp: str = "") -> Path:
    path.write_text(render_html(view_from_report(report, stamp=stamp)), encoding="utf-8")
    return path


def view_from_report(report: dict, *, stamp: str = "") -> dict:
    cases = _cases_by_id()
    records = _records(report.get("pluginDir") or "")
    always = [record["id"] for record in records if record["alwaysApply"]]
    steps = []
    for step in report.get("steps") or []:
        case = cases.get(step.get("id") or "", {})
        read = case.get("read")
        repeat = bool(case.get("resume_previous"))
        tool_expected: list[str] | None
        if not read:
            tool_expected = None
        elif repeat:
            tool_expected = []
        else:
            tool_expected = scoped_rule_ids(records, read) if records else []
        events = _read_jsonl(step.get("trace") or "")
        steps.append(
            {
                "id": step.get("id") or "",
                "title": STEP_TITLE.get(step.get("id") or "", step.get("id") or ""),
                "status": step.get("status") or "",
                "reason": step.get("reason") or "",
                "tools": step.get("tools") or [],
                "sessionId": step.get("sessionId") or "",
                "prompt": case.get("prompt") or "",
                "read": read,
                "always": always,
                "toolExpected": tool_expected,
                "commands": _commands(_read_jsonl(step.get("codexEvents") or "")),
                "events": [
                    {
                        "event": row.get("event") or "",
                        "path": row.get("path") or "",
                        "injected": list(row.get("injected") or []),
                    }
                    for row in events
                    if isinstance(row, dict)
                ],
                "traceMissing": bool(step.get("trace")) and not events and not Path(step["trace"]).is_file(),
            }
        )
    statuses = [step["status"] for step in steps]
    verdict = "pass" if statuses and all(status in OK_STATUS for status in statuses) else "fail"
    return {
        "agent": report.get("agent") or "",
        "plugin": report.get("plugin") or "",
        "pluginDir": report.get("pluginDir") or "",
        "stamp": _format_stamp(stamp),
        "install": (report.get("install") or {}).get("status") or "",
        "verdict": verdict,
        "passed": sum(1 for status in statuses if status == "pass"),
        "total": len(steps),
        "steps": steps,
    }


def render_html(view: dict) -> str:
    verdict = view.get("verdict") or "fail"
    label = "通过" if verdict == "pass" else "未通过"
    agent = _esc(view.get("agent") or "")
    plugin = _esc(view.get("plugin") or "")
    steps = "\n".join(_step_html(index, step) for index, step in enumerate(view.get("steps") or [], start=1))
    install = view.get("install") or ""
    install_html = f"<div><dt>插件安装</dt><dd>{_esc(install)}</dd></div>" if install else ""
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>规则注入评测 · {agent} · {label}</title>
<style>
:root {{
  --paper: #f3efe6;
  --ink: #1c1915;
  --muted: #6d655c;
  --line: #ddd4c6;
  --card: #fffdf8;
  --pass: #1d6b45;
  --pass-bg: #e7f3ec;
  --fail: #8d2f2a;
  --fail-bg: #f8e8e4;
  --warn: #8a5a12;
  --warn-bg: #f8efd8;
  --accent: #c4552a;
}}
* {{ box-sizing: border-box; }}
body {{
  margin: 0;
  background: var(--paper);
  color: var(--ink);
  font-family: "Avenir Next", "PingFang SC", "Hiragino Sans GB", sans-serif;
  line-height: 1.5;
}}
main {{ max-width: 880px; margin: 0 auto; padding: 48px 24px 72px; }}
header {{
  display: grid;
  grid-template-columns: 1fr auto;
  gap: 8px 24px;
  align-items: end;
  border-bottom: 1px solid var(--ink);
  padding-bottom: 24px;
}}
.kicker {{
  margin: 0;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  font-size: 12px;
  color: var(--accent);
}}
h1 {{
  margin: 4px 0 0;
  font-family: "Iowan Old Style", Palatino, "Songti SC", serif;
  font-weight: 500;
  font-size: 40px;
  letter-spacing: -0.03em;
}}
.verdict {{
  margin: 0;
  padding: 8px 14px;
  border-radius: 999px;
  font-weight: 650;
  background: var(--fail-bg);
  color: var(--fail);
}}
.verdict.pass {{ background: var(--pass-bg); color: var(--pass); }}
.meta {{
  grid-column: 1 / -1;
  display: flex;
  flex-wrap: wrap;
  gap: 18px 28px;
  margin: 8px 0 0;
}}
.meta div {{ min-width: 140px; }}
dt {{ font-size: 12px; color: var(--muted); }}
dd {{ margin: 0; font-variant-numeric: tabular-nums; }}
ol.steps {{ list-style: none; margin: 28px 0 0; padding: 0; }}
li.step {{
  position: relative;
  margin: 0 0 16px;
  padding: 18px 18px 16px 68px;
  background: var(--card);
  border: 1px solid var(--line);
  border-radius: 16px;
}}
.index {{
  position: absolute;
  left: 16px;
  top: 18px;
  width: 36px;
  height: 36px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  background: var(--ink);
  color: var(--paper);
  font-variant-numeric: tabular-nums;
}}
.step h2 {{
  margin: 0;
  font-size: 20px;
  font-weight: 650;
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
}}
.badge {{
  font-size: 12px;
  font-weight: 650;
  padding: 3px 8px;
  border-radius: 999px;
  background: var(--fail-bg);
  color: var(--fail);
}}
.badge.pass {{ background: var(--pass-bg); color: var(--pass); }}
.badge.warn {{ background: var(--warn-bg); color: var(--warn); }}
.prompt, .reason, .session {{ margin: 8px 0 0; color: var(--muted); font-size: 14px; }}
.reason {{ color: var(--fail); }}
pre {{
  margin: 12px 0 0;
  padding: 10px 12px;
  overflow: auto;
  background: #f6f1e8;
  border-radius: 10px;
  font-family: "SF Mono", ui-monospace, Menlo, monospace;
  font-size: 12px;
}}
table {{ width: 100%; border-collapse: collapse; margin-top: 12px; font-size: 14px; }}
th {{ text-align: left; font-size: 12px; color: var(--muted); font-weight: 600; padding: 0 12px 6px 0; }}
td {{ vertical-align: top; padding: 8px 12px 8px 0; border-top: 1px solid var(--line); }}
th:nth-child(1), td:nth-child(1) {{ width: 128px; white-space: nowrap; }}
th:nth-child(2), td:nth-child(2) {{ width: 148px; }}
.pills {{ display: flex; flex-wrap: wrap; gap: 6px; }}
.pill {{
  padding: 2px 8px;
  border-radius: 999px;
  background: #efe6d8;
  font-family: "SF Mono", ui-monospace, Menlo, monospace;
  font-size: 12px;
}}
.pill.empty {{ background: transparent; border: 1px dashed var(--line); color: var(--muted); }}
.path {{ font-family: "SF Mono", ui-monospace, Menlo, monospace; font-size: 12px; }}
footer {{ margin-top: 28px; color: var(--muted); font-size: 13px; }}
</style>
</head>
<body>
<main>
<header>
  <p class="kicker">规则注入评测</p>
  <p class="verdict {verdict}">{label}</p>
  <h1>{agent} · {plugin}</h1>
  <dl class="meta">
    <div><dt>结果</dt><dd>{view.get("passed", 0)} / {view.get("total", 0)} 步通过</dd></div>
    <div><dt>时间</dt><dd>{_esc(view.get("stamp") or "")}</dd></div>
    <div><dt>插件目录</dt><dd>{_esc(view.get("pluginDir") or "")}</dd></div>
    {install_html}
  </dl>
</header>
<ol class="steps">
{steps}
</ol>
<footer>判定依据是钩子写下的 trace，不是模型回复。</footer>
</main>
</body>
</html>
"""


def _step_html(index: int, step: dict) -> str:
    status = step.get("status") or ""
    tone = "pass" if status == "pass" else "warn" if status in {"matcher-miss", "no-tool", "skipped", "no-credential"} else "fail"
    reason = f'<p class="reason">{_esc(step.get("reason") or "")}</p>' if step.get("reason") else ""
    tools = step.get("tools") or []
    tools_html = f'<p class="session">工具 { _esc(", ".join(tools)) }</p>' if tools else ""
    session = step.get("sessionId") or ""
    session_html = f'<p class="session">{_esc(session)}</p>' if session else ""
    prompt = step.get("prompt") or ""
    prompt_html = f'<p class="prompt">{_esc(prompt)}</p>' if prompt else ""
    commands = step.get("commands") or []
    command_html = ""
    if commands:
        command_html = "<pre>" + "\n".join(_esc(command) for command in commands) + "</pre>"
    expected = _expected_html(step)
    events = step.get("events") or []
    if events:
        rows = "\n".join(_event_row(event) for event in events)
    elif step.get("traceMissing"):
        rows = '<tr><td colspan="3">trace 文件已经不在。</td></tr>'
    else:
        rows = '<tr><td colspan="3">没有 trace。</td></tr>'
    return f"""<li class="step">
  <span class="index">{index}</span>
  <h2>{_esc(step.get("title") or step.get("id") or "")}<span class="badge {tone}">{_esc(STATUS_LABEL.get(status, status))}</span></h2>
  {prompt_html}
  {session_html}
  {reason}
  {tools_html}
  {command_html}
  {expected}
  <table>
    <thead><tr><th>事件</th><th>路径</th><th>实际注入</th></tr></thead>
    <tbody>
    {rows}
    </tbody>
  </table>
</li>"""


def _expected_html(step: dict) -> str:
    always = step.get("always") or []
    tool_expected = step.get("toolExpected")
    parts = []
    if always:
        parts.append(f"<div><dt>会话开始预期</dt><dd>{_pills(always)}</dd></div>")
    if tool_expected is None:
        parts.append("<div><dt>读文件</dt><dd>这一步不应调用读文件工具</dd></div>")
    else:
        label = "再次读取预期" if step.get("id") == "read-tsx-again" else "读文件预期"
        parts.append(f"<div><dt>{label}</dt><dd>{_pills(tool_expected)}</dd></div>")
    return f'<dl class="meta">{"".join(parts)}</dl>' if parts else ""


def _event_row(event: dict) -> str:
    path = event.get("path") or ""
    path_html = f'<span class="path">{_esc(path)}</span>' if path else "—"
    return (
        "<tr>"
        f"<td>{_esc(event.get('event') or '')}</td>"
        f"<td>{path_html}</td>"
        f"<td>{_pills(event.get('injected') or [])}</td>"
        "</tr>"
    )


def _pills(ids: list[str]) -> str:
    if not ids:
        return '<span class="pill empty">未注入</span>'
    return '<span class="pills">' + "".join(f'<span class="pill">{_esc(item)}</span>' for item in ids) + "</span>"


def _commands(events: list[dict]) -> list[str]:
    found: list[str] = []
    for item in tool_items(events):
        command = item.get("command")
        if isinstance(command, str) and command and command not in found:
            found.append(command)
    return found


def _cases_by_id() -> dict[str, dict]:
    if not CASES_PATH.is_file():
        return {}
    data = json.loads(CASES_PATH.read_text(encoding="utf-8"))
    return {step["id"]: step for step in data.get("steps") or []}


def _records(plugin_dir: str) -> list[dict]:
    rules = Path(plugin_dir) / "rules" if plugin_dir else Path()
    if not rules.is_dir():
        return []
    return load_rendered_rules(rules)


def _read_jsonl(path: str) -> list[dict]:
    if not path:
        return []
    file = Path(path)
    if not file.is_file():
        return []
    rows = []
    for line in file.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict):
            rows.append(value)
    return rows


def _format_stamp(stamp: str) -> str:
    if not stamp:
        return ""
    try:
        moment = datetime.strptime(stamp, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        return stamp
    return moment.astimezone().strftime("%Y-%m-%d %H:%M")


def _esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def _render_saved(report_path: Path) -> Path:
    report = json.loads(report_path.read_text(encoding="utf-8"))
    target = report_path.with_name("report.html")
    return write_report_page(target, report, stamp=report_path.parent.name)


if __name__ == "__main__":
    import sys

    source = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    if source is None:
        runs = sorted((EVAL_DIR / ".runs").glob("*/report.json"))
        if not runs:
            raise SystemExit("没有 report.json")
        source = runs[-1]
    print(_render_saved(source))
