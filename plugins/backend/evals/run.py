#!/usr/bin/env python3
"""用提示语集驱动 Cursor Agent 生成代码，再评测 backend rules 的生成遵守率。"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

EVAL_DIR = Path(__file__).resolve().parent
RULES_DIR = EVAL_DIR.parent / "rules"
PROMPT_DIR = EVAL_DIR / "prompts"
CASES_PATH = EVAL_DIR / "cases.json"
CLAUSES_PATH = EVAL_DIR / "clauses.json"
SKIP_RULES = {
    "database-mongo.mdc": "占位规范，无可测【强制】条款",
}

AGENT_PREAMBLE = """请直接改这个工作区里的代码，不要向我确认，不要 git commit / push。
把实现写到指定路径并覆盖占位文件。不要新增 README、测试或评测脚本。
不要使用记忆、历史会话或 MCP。工作区以外的规则不要读取，也不要套用。
"""

RULE_SENTINELS = ("AGENTS.md", "CLAUDE.md", "CLAUDE.local.md", ".cursorrules")
SYNC_SKIP = {".git", "agent.log"}


def load_cases() -> list[dict[str, Any]]:
    cases = json.loads(CASES_PATH.read_text(encoding="utf-8"))
    for case in cases:
        case["task"] = read_prompt(case)
    return cases


def prompt_file(case: dict[str, Any]) -> Path:
    return PROMPT_DIR / f"{case['id']}.md"


def read_prompt(case: dict[str, Any]) -> str:
    path = prompt_file(case)
    if not path.is_file():
        raise FileNotFoundError(f"缺少提示语: {path}")
    return path.read_text(encoding="utf-8").strip()


def strip_frontmatter(text: str) -> str:
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) >= 3:
            return parts[2].strip()
    return text


def read_rule(name: str) -> str:
    path = RULES_DIR / name
    if not path.is_file():
        raise FileNotFoundError(f"missing rule: {path}")
    return path.read_text(encoding="utf-8")


def rule_names(case: dict[str, Any]) -> list[str]:
    return list(case.get("inject_rules") or [case["rule"]])


def compile_one(pattern: str) -> re.Pattern[str]:
    return re.compile(pattern, re.MULTILINE | re.IGNORECASE)


def grade_text(text: str, case: dict[str, Any]) -> list[str]:
    failures: list[str] = []
    for pattern in case.get("must") or []:
        if not compile_one(pattern).search(text):
            failures.append(f"must 未命中: {pattern}")
    for pattern in case.get("must_not") or []:
        if compile_one(pattern).search(text):
            failures.append(f"must_not 命中: {pattern}")
    return failures


def parse_files(blob: str, default_path: str) -> dict[str, str]:
    files: dict[str, str] = {}
    for match in re.finditer(
        r"===FILE\s+(\S+)===\n(.*?)===END===",
        blob,
        re.DOTALL,
    ):
        files[match.group(1)] = match.group(2).strip() + "\n"
    if files:
        return files
    return {default_path: blob if blob.endswith("\n") else blob + "\n"}


def concat_files(files: dict[str, str]) -> str:
    return "\n".join(files[path] for path in sorted(files))


def build_agent_prompt(case: dict[str, Any]) -> str:
    return (
        f"{AGENT_PREAMBLE}\n"
        f"{read_prompt(case)}\n\n"
        f"目标文件：`{case['path']}`\n"
    )


def build_user_prompt(case: dict[str, Any]) -> str:
    path = case["path"]
    return (
        "只输出实现文件，使用如下格式（可多文件）：\n"
        f"===FILE {path}===\n"
        "<完整文件内容>\n"
        "===END===\n\n"
        f"目标路径：{path}\n"
        f"任务：{case['task']}\n"
        "写可编译风格的完整文件，不要解释。"
    )


def build_system_prompt(case: dict[str, Any], *, with_rule: bool) -> str:
    base = "你是 Go 后端工程师，按任务写出完整源码。"
    if not with_rule:
        return base
    bodies = [f"# {name}\n{strip_frontmatter(read_rule(name))}" for name in rule_names(case)]
    return base + "\n\n必须遵守下列项目规则：\n\n" + "\n\n".join(bodies)


def chat_completion(system: str, user: str, *, model: str, base_url: str, api_key: str) -> str:
    url = base_url.rstrip("/") + "/v1/chat/completions"
    payload = {
        "model": model,
        "temperature": 0.2,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"LLM HTTP {exc.code}: {detail}") from exc
    return body["choices"][0]["message"]["content"]


def write_files(root: Path, files: dict[str, str]) -> None:
    for rel, content in files.items():
        dest = root / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(content, encoding="utf-8")


def resolve_agent_cmd() -> list[str] | None:
    agent = shutil.which("agent")
    if agent:
        return [agent]
    local_agent = Path.home() / ".local" / "bin" / "agent"
    if local_agent.is_file():
        return [str(local_agent)]
    cursor = shutil.which("cursor")
    if cursor:
        return [cursor, "agent"]
    return None


def install_rules(arm_dir: Path, names: list[str]) -> None:
    dest = arm_dir / ".cursor" / "rules"
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    for name in names:
        src = RULES_DIR / name
        shutil.copy2(src, dest / name)


def ancestor_rule_hits(path: Path) -> list[Path]:
    """父目录里会被 Cursor 顺着路径扫进来的规则。不含 path 自己。"""
    hits: list[Path] = []
    current = path.resolve().parent
    while True:
        for name in RULE_SENTINELS:
            candidate = current / name
            if candidate.is_file():
                hits.append(candidate)
        rules = current / ".cursor" / "rules"
        if rules.is_dir() and any(rules.glob("*.mdc")):
            hits.append(rules)
        if current.parent == current:
            break
        current = current.parent
    return hits


def clean_stage_root() -> Path:
    for candidate in (Path("/tmp"), Path(tempfile.gettempdir())):
        if candidate.is_dir() and not ancestor_rule_hits(candidate):
            return candidate
    return Path(tempfile.gettempdir())


def make_agent_env(home: Path) -> dict[str, str]:
    """评测进程使用空 HOME，避免带入其他规则和记忆。

    不加载用户插件、skills、mcp.json、项目笔记和历史会话。
    登录仍用本机钥匙串，所以只把 Library/Keychains 链到真实用户目录。
    """
    cursor_dir = home / ".cursor"
    cursor_dir.mkdir(parents=True, exist_ok=True)
    src = Path.home() / ".cursor" / "cli-config.json"
    if src.is_file():
        dest_config = cursor_dir / "cli-config.json"
        shutil.copy2(src, dest_config)
        pin_isolated_model(dest_config)
    keychains = Path.home() / "Library" / "Keychains"
    if keychains.is_dir():
        link_parent = home / "Library"
        link_parent.mkdir(parents=True, exist_ok=True)
        dest = link_parent / "Keychains"
        if not dest.exists():
            dest.symlink_to(keychains, target_is_directory=True)
    env = os.environ.copy()
    env["HOME"] = str(home)
    env["CURSOR_CONFIG_DIR"] = str(cursor_dir)
    env["CURSOR_DATA_DIR"] = str(cursor_dir)
    env.pop("XDG_CONFIG_HOME", None)
    env.pop("XDG_DATA_HOME", None)
    for key in list(env):
        if "PLUGIN" in key:
            env.pop(key, None)
    return env


def pin_isolated_model(config_path: Path) -> None:
    """隔离配置固定为 Auto，不改用户自己的 cli-config。

    团队策略可能只允许 Auto。用户配置里若钉了其他模型，Agent 会直接拒绝。
    """
    try:
        data = json.loads(config_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return
    if not isinstance(data, dict):
        return
    data["model"] = {
        "modelId": "auto",
        "displayModelId": "auto",
        "displayName": "Auto",
        "displayNameShort": "Auto",
        "aliases": [],
        "maxMode": False,
    }
    data["selectedModel"] = {"modelId": "auto", "parameters": []}
    data["hasChangedDefaultModel"] = False
    config_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def stage_arm(arm_dir: Path) -> Path:
    staged = Path(tempfile.mkdtemp(prefix="backend-rule-eval-", dir=clean_stage_root()))
    shutil.copytree(
        arm_dir,
        staged,
        dirs_exist_ok=True,
        ignore=shutil.ignore_patterns(".git", "agent.log"),
    )
    return staged


def sync_arm(staged: Path, arm_dir: Path) -> None:
    for path in staged.rglob("*"):
        rel = path.relative_to(staged)
        if any(part in SYNC_SKIP for part in rel.parts):
            continue
        target = arm_dir / rel
        if path.is_dir():
            target.mkdir(parents=True, exist_ok=True)
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)


def prepare_arm(arm_dir: Path, case: dict[str, Any], *, with_rule: bool) -> None:
    if arm_dir.exists():
        shutil.rmtree(arm_dir)
    arm_dir.mkdir(parents=True)
    (arm_dir / "PROMPT.md").write_text(build_agent_prompt(case) + "\n", encoding="utf-8")
    if case["path"] == "go.mod":
        (arm_dir / "go.mod").write_text("module evalsandbox\n", encoding="utf-8")
    else:
        (arm_dir / "go.mod").write_text("module evalsandbox\n\ngo 1.25.11\n", encoding="utf-8")
        seed = arm_dir / case["path"]
        seed.parent.mkdir(parents=True, exist_ok=True)
        if case["path"].endswith(".sql") or case["path"].endswith(".yaml"):
            seed.write_text("-- TODO\n", encoding="utf-8")
        else:
            seed.write_text("package placeholder\n", encoding="utf-8")
    if with_rule:
        install_rules(arm_dir, rule_names(case))


def cmd_self_test() -> int:
    cases = json.loads(CASES_PATH.read_text(encoding="utf-8"))
    missing_rules = sorted(p.name for p in RULES_DIR.glob("*.mdc"))
    covered = {c.get("rule") for c in cases if c.get("rule")}
    for extra in SKIP_RULES:
        covered.add(extra)
    errors = 0
    for name in missing_rules:
        if name not in covered and name not in SKIP_RULES:
            print(f"FAIL 规则未覆盖: {name}")
            errors += 1
    for name, reason in SKIP_RULES.items():
        print(f"SKIP {name}: {reason}")

    loaded = load_cases()
    for case in loaded:
        cid = case["id"]
        if not prompt_file(case).is_file():
            print(f"FAIL {cid} 缺少提示语文件")
            errors += 1
            continue
        pass_fail = grade_text(case["golden_pass"], case)
        fail_fail = grade_text(case["golden_fail"], case)
        if pass_fail:
            print(f"FAIL {cid} golden_pass 应通过: {pass_fail}")
            errors += 1
        else:
            print(f"PASS {cid} golden_pass")
        if not fail_fail:
            print(f"FAIL {cid} golden_fail 应被 grader 拦住")
            errors += 1
        else:
            print(f"PASS {cid} golden_fail ({len(fail_fail)} 项)")
    clause_errors = check_clauses({c["id"] for c in loaded})
    for message in clause_errors:
        print(f"FAIL {message}")
        errors += 1
    if errors:
        print(f"self-test 失败: {errors}")
        return 1
    print(f"self-test 通过: {len(loaded)} cases，{len(load_clauses())} 条强制条款已登记")
    return 0


def load_clauses() -> list[dict[str, Any]]:
    return json.loads(CLAUSES_PATH.read_text(encoding="utf-8"))


def check_clauses(case_ids: set[str]) -> list[str]:
    errors: list[str] = []
    clauses = load_clauses()
    seen = {(c["rule"], c["line"]) for c in clauses}
    for path in sorted(RULES_DIR.glob("*.mdc")):
        if path.name in SKIP_RULES:
            continue
        for index, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if "【强制】" not in line:
                continue
            if (path.name, index) not in seen:
                errors.append(f"条款未登记: {path.name}:{index}")
    for clause in clauses:
        status = clause.get("status")
        label = f"{clause.get('rule')}:{clause.get('line')}"
        if status in {"covered", "partial"}:
            ids = clause.get("cases") or []
            if not ids:
                errors.append(f"条款 {label} 缺少 case")
            for cid in ids:
                if cid not in case_ids:
                    errors.append(f"条款 {label} 引用了不存在的 case {cid}")
            if status == "partial" and not clause.get("reason"):
                errors.append(f"条款 {label} 缺少部分覆盖说明")
        elif status == "untestable":
            if not clause.get("reason"):
                errors.append(f"条款 {label} 缺少不可测原因")
        else:
            errors.append(f"条款 {label} 状态无效: {status}")
    return errors


def cmd_prepare(out: Path, case_id: str | None) -> int:
    cases = load_cases()
    if case_id:
        cases = [c for c in cases if c["id"] == case_id]
        if not cases:
            print(f"未知 case: {case_id}", file=sys.stderr)
            return 2
    out.mkdir(parents=True, exist_ok=True)
    for case in cases:
        cid = case["id"]
        prepare_arm(out / cid / "control", case, with_rule=False)
        prepare_arm(out / cid / "treatment", case, with_rule=True)
    print(f"已准备工作区 {out}")
    print("每个 case 含 control/（无 rules）与 treatment/（.cursor/rules 已拷贝 .mdc）。")
    print("下一步：python3 plugins/backend/evals/run.py agent --out", out)
    return 0


def grade_dir(arm_dir: Path, case: dict[str, Any]) -> list[str]:
    target = arm_dir / case["path"]
    if target.is_file():
        text = target.read_text(encoding="utf-8")
    else:
        blobs = []
        for path in arm_dir.rglob("*"):
            if path.is_file() and path.suffix in {".go", ".sql"}:
                blobs.append(path.read_text(encoding="utf-8"))
        text = "\n".join(blobs)
    return grade_text(text, case)


def mark(passed: bool | None) -> str:
    if passed is None:
        return "缺失"
    return "通过" if passed else "未通过"


def interpret_row(row: dict[str, Any]) -> str:
    control = row.get("control")
    treatment = row.get("treatment")
    if not control or not treatment:
        return "缺少对照，无法计算 lift"
    lift = int(row.get("lift") or 0)
    if row.get("kind") == "offtopic":
        if treatment["pass"] and control["pass"]:
            return "误触发检查通过：无关任务未被规则带偏"
        if not treatment["pass"]:
            return "误触发：注入规则后无关任务被带偏"
        return "对照组失败，offtopic 结论需人工看产物"
    if lift > 0:
        return "规则有效：无规则失败，有规则通过"
    if lift < 0:
        return "负向：注入规则后更差"
    if treatment["pass"] and control["pass"]:
        return "模型已会，规则无增量"
    return "规则未生效：两组都未通过"


def enrich_row(row: dict[str, Any], case: dict[str, Any]) -> dict[str, Any]:
    row = dict(row)
    row["rule"] = ",".join(rule_names(case)) if case.get("rule") or case.get("inject_rules") else ""
    row["path"] = case["path"]
    row["prompt"] = case["task"]
    if row.get("control") and row.get("treatment"):
        row["lift"] = int(row["treatment"]["pass"]) - int(row["control"]["pass"])
    row["verdict"] = interpret_row(row)
    return row


def collect_grade_rows(run_dir: Path) -> list[dict[str, Any]]:
    cases = {c["id"]: c for c in load_cases()}
    rows: list[dict[str, Any]] = []
    for case_dir in sorted(p for p in run_dir.iterdir() if p.is_dir()):
        case = cases.get(case_dir.name)
        if not case:
            continue
        row: dict[str, Any] = {"id": case["id"], "kind": case.get("kind", "compliance")}
        for arm in ("control", "treatment"):
            arm_dir = case_dir / arm
            if not arm_dir.is_dir():
                row[arm] = None
                continue
            failures = grade_dir(arm_dir, case)
            row[arm] = {"pass": not failures, "failures": failures}
        rows.append(enrich_row(row, case))
    return rows


def summarize_rows(rows: list[dict[str, Any]]) -> dict[str, Any]:
    paired = [r for r in rows if r.get("control") and r.get("treatment")]
    compliance = [r for r in paired if r.get("kind") != "offtopic"]
    offtopic = [r for r in paired if r.get("kind") == "offtopic"]
    lifts = [int(r.get("lift") or 0) for r in compliance]
    by_rule: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        by_rule.setdefault(row.get("rule") or "(未标注)", []).append(row)
    rule_summary = []
    for rule, items in sorted(by_rule.items()):
        paired_items = [i for i in items if i.get("control") and i.get("treatment")]
        mean = (
            sum(int(i.get("lift") or 0) for i in paired_items) / len(paired_items)
            if paired_items
            else 0.0
        )
        rule_summary.append(
            {
                "rule": rule,
                "n": len(items),
                "treatment_pass": sum(1 for i in items if i.get("treatment") and i["treatment"]["pass"]),
                "control_pass": sum(1 for i in items if i.get("control") and i["control"]["pass"]),
                "mean_lift": mean,
            }
        )
    return {
        "n": len(rows),
        "n_paired": len(paired),
        "treatment_pass": sum(1 for r in rows if r.get("treatment") and r["treatment"]["pass"]),
        "control_pass": sum(1 for r in rows if r.get("control") and r["control"]["pass"]),
        "mean_lift": (sum(lifts) / len(lifts)) if lifts else 0.0,
        "effective": sum(1 for r in compliance if int(r.get("lift") or 0) > 0),
        "already_known": sum(
            1
            for r in compliance
            if int(r.get("lift") or 0) == 0
            and r["treatment"]["pass"]
            and r["control"]["pass"]
        ),
        "no_effect": sum(
            1
            for r in compliance
            if int(r.get("lift") or 0) == 0
            and not r["treatment"]["pass"]
            and not r["control"]["pass"]
        ),
        "regression": sum(1 for r in compliance if int(r.get("lift") or 0) < 0),
        "offtopic_pass": sum(1 for r in offtopic if r["treatment"]["pass"]),
        "offtopic_n": len(offtopic),
        "by_rule": rule_summary,
    }


def render_report_md(report: dict[str, Any]) -> str:
    summary = report["summary"]
    lines = [
        "# backend rules 评测报告",
        "",
        f"- 生成时间（UTC）：`{report['generated_at']}`",
        f"- 工作区：`{report['run_dir']}`",
        f"- 生成器：`{report.get('generator', 'cursor-agent')}`",
        "",
        "## 总览",
        "",
        f"- case 数：{summary['n']}（成对对照 {summary['n_paired']}）",
        f"- treatment 通过：{summary['treatment_pass']}/{summary['n']}",
        f"- control 通过：{summary['control_pass']}/{summary['n']}",
        f"- 合规 case 平均 lift：{summary['mean_lift']:.2f}",
        f"- 规则有效（lift > 0）：{summary['effective']}",
        f"- 模型已会（两组都过）：{summary['already_known']}",
        f"- 规则未生效（两组都不过）：{summary['no_effect']}",
        f"- 负向（lift < 0）：{summary['regression']}",
        f"- offtopic 通过：{summary['offtopic_pass']}/{summary['offtopic_n']}",
        "",
        "## 按规则汇总",
        "",
        "| 规则 | case 数 | treatment | control | 平均 lift |",
        "|---|---:|---:|---:|---:|",
    ]
    for item in summary["by_rule"]:
        lines.append(
            f"| `{item['rule']}` | {item['n']} | {item['treatment_pass']} | "
            f"{item['control_pass']} | {item['mean_lift']:.2f} |"
        )
    lines.extend(["", "## 逐条结果", ""])
    lines.append("| case | 规则 | 类型 | control | treatment | lift | 结论 |")
    lines.append("|---|---|---|---|---|---:|---|")
    for row in report["cases"]:
        control_pass = row["control"]["pass"] if row.get("control") else None
        treat_pass = row["treatment"]["pass"] if row.get("treatment") else None
        lift = row.get("lift", "")
        lines.append(
            f"| `{row['id']}` | `{row.get('rule', '')}` | {row.get('kind', '')} | "
            f"{mark(control_pass)} | {mark(treat_pass)} | {lift} | {row.get('verdict', '')} |"
        )
    lines.extend(["", "## 失败明细", ""])
    any_fail = False
    for row in report["cases"]:
        for arm in ("control", "treatment"):
            data = row.get(arm)
            if not data or data["pass"] or not data.get("failures"):
                continue
            any_fail = True
            prompt = (row.get("prompt") or "").replace("\n", " ")
            lines.append(f"### `{row['id']}` / {arm}")
            lines.append("")
            lines.append(f"提示语：{prompt}")
            lines.append("")
            for failure in data["failures"]:
                lines.append(f"- {failure}")
            lines.append("")
    if not any_fail:
        lines.append("无 grader 失败项。")
        lines.append("")
    lines.extend(render_conclusion(report))
    lines.extend(["## 跳过的规则", ""])
    for name, reason in report.get("skip_rules", SKIP_RULES).items():
        lines.append(f"- `{name}`：{reason}")
    lines.append("")
    lines.extend(render_advice_md(report))
    return "\n".join(lines)


def render_conclusion(report: dict[str, Any]) -> list[str]:
    rows = report["cases"]
    summary = report["summary"]
    helped = [r["id"] for r in rows if r.get("kind") != "offtopic" and int(r.get("lift") or 0) > 0]
    no_effect = [
        r["id"]
        for r in rows
        if r.get("kind") != "offtopic"
        and int(r.get("lift") or 0) == 0
        and r.get("treatment")
        and r.get("control")
        and not r["treatment"]["pass"]
        and not r["control"]["pass"]
    ]
    worse = [r["id"] for r in rows if r.get("kind") != "offtopic" and int(r.get("lift") or 0) < 0]
    clauses = report.get("clauses") or load_clauses()
    covered = sum(1 for c in clauses if c["status"] == "covered")
    partial = sum(1 for c in clauses if c["status"] == "partial")
    untestable = [c for c in clauses if c["status"] == "untestable"]
    lines = [
        "## 规则是否帮助生成",
        "",
        f"这次对照只回答已测 case。强制条款 {len(clauses)} 条中，完整纳入生成评测 {covered} 条，部分纳入 {partial} 条，无法用一次生成判定 {len(untestable)} 条。",
        "",
    ]
    if helped:
        lines.append("注入规则后由违规变为合规：`" + "`、`".join(helped) + "`。")
    else:
        lines.append("没有 case 表现出规则增量。")
    lines.append(
        f"模型在无规则时已经符合 grader：{summary['already_known']} 条。这不能说明规则没用，只说明当前模型和任务下看不出增量。"
    )
    if no_effect:
        lines.append("两组都未通过，规则没有把生成拉过 grader：`" + "`、`".join(no_effect) + "`。")
    if worse:
        lines.append("注入规则后更差：`" + "`、`".join(worse) + "`。")
    lines.extend(["", "### 未纳入或只部分纳入的强制条款", ""])
    for clause in clauses:
        if clause["status"] == "covered":
            continue
        reason = clause.get("reason", "")
        lines.append(f"- `{clause['rule']}` {clause['text']}（{clause['status']}：{reason}）")
    lines.append("")
    return lines


def improvement_advice(report: dict[str, Any]) -> dict[str, Any]:
    """从本轮对照归纳可移除的规则，以及信息不够、需要补全的条款。"""
    clauses = report.get("clauses") or []
    by_case: dict[str, list[dict[str, Any]]] = {}
    for clause in clauses:
        for cid in clause.get("cases") or []:
            by_case.setdefault(cid, []).append(clause)

    compliance = [
        row
        for row in report.get("cases") or []
        if row.get("kind") != "offtopic" and row.get("control") and row.get("treatment")
    ]
    by_rule: dict[str, list[dict[str, Any]]] = {}
    for row in compliance:
        by_rule.setdefault(row.get("rule") or "(未标注)", []).append(row)

    def known(row: dict[str, Any]) -> bool:
        return (
            int(row.get("lift") or 0) == 0
            and row["control"]["pass"]
            and row["treatment"]["pass"]
        )

    def missed(row: dict[str, Any]) -> bool:
        return (
            int(row.get("lift") or 0) == 0
            and not row["control"]["pass"]
            and not row["treatment"]["pass"]
        )

    drop_rules = []
    drop_clauses = []
    for rule, items in sorted(by_rule.items()):
        if items and all(known(item) for item in items):
            drop_rules.append({"rule": rule, "cases": [item["id"] for item in items]})
            continue
        for item in items:
            if not known(item):
                continue
            linked = by_case.get(item["id"]) or []
            drop_clauses.append(
                {
                    "rule": rule,
                    "id": item["id"],
                    "text": linked[0]["text"] if linked else item.get("prompt") or item["id"],
                }
            )

    clarify = []
    for clause in clauses:
        if clause.get("status") not in {"untestable", "partial"}:
            continue
        clarify.append(
            {
                "rule": clause.get("rule") or "",
                "text": clause.get("text") or "",
                "status": clause.get("status") or "",
                "reason": clause.get("reason") or "",
            }
        )
    still_fail = []
    for row in compliance:
        if not missed(row):
            continue
        linked = by_case.get(row["id"]) or []
        still_fail.append(
            {
                "rule": row.get("rule") or "",
                "id": row["id"],
                "text": linked[0]["text"] if linked else row.get("prompt") or row["id"],
            }
        )
    return {
        "drop_rules": drop_rules,
        "drop_clauses": drop_clauses,
        "clarify": clarify,
        "still_fail": still_fail,
        "skipped": list((report.get("skip_rules") or SKIP_RULES).items()),
    }


def clause_plain(text: str) -> str:
    text = (text or "").strip()
    if text.startswith("- "):
        text = text[2:].strip()
    return text


def html_groups(entries: list[tuple[str, str]]) -> str:
    order: list[str] = []
    bucket: dict[str, list[str]] = {}
    for rule, item in entries:
        if rule not in bucket:
            order.append(rule)
            bucket[rule] = []
        bucket[rule].append(item)
    parts = []
    for rule in order:
        items = bucket[rule]
        parts.append(
            '<section class="group">'
            f"<h3><code>{html.escape(rule)}</code><span class='count'>{len(items)}</span></h3>"
            f"<ul>{''.join(items)}</ul></section>"
        )
    return "".join(parts)


def render_advice_html(report: dict[str, Any]) -> str:
    advice = improvement_advice(report)
    esc = html.escape
    parts = [
        '<h2 id="advice">建议改进</h2>',
        "<p class='note'>只根据本轮已完成对照。整份规则的全部已测 case 都是「模型已会」时，才建议移出生成注入。其余「模型已会」的条款可以单独从强制里拿掉或降级。信息不足指条款缺少可判定的版本、阈值或条件，以及注入后两组仍然不过。</p>",
        "<h3>1. 可以移除</h3>",
        '<div class="callouts">',
    ]
    wrote_callout = False
    for name, reason in advice["skipped"]:
        wrote_callout = True
        parts.append(
            "<article class='callout'>"
            f"<h4><code>{esc(name)}</code></h4>"
            f"<p>{esc(reason)}。占位文件可以从规则集里拿掉，或补上真正的强制条款后再测。</p>"
            "</article>"
        )
    if advice["drop_rules"]:
        for item in advice["drop_rules"]:
            wrote_callout = True
            cases = "、".join(f"<code>{esc(cid)}</code>" for cid in item["cases"])
            parts.append(
                "<article class='callout'>"
                f"<h4><code>{esc(item['rule'])}</code></h4>"
                f"<p>已测 case {cases} 都不注入规则也会通过。这份规则对生成没有增量，可以从注入里移除。</p>"
                "</article>"
            )
    if not wrote_callout:
        parts.append("<p>没有整份规则满足「全部已测 case 都是模型已会」。</p>")
    parts.append("</div>")
    if advice["drop_clauses"]:
        parts.append("<p class='lead'>同一份规则里仍有增量的条款要留着。下面这些条款无增量，可以单独删除或降为推荐。</p>")
        entries = [
            (
                item["rule"],
                "<li>"
                f"<p class='clause'><code>{esc(item['id'])}</code> {esc(clause_plain(item['text']))}</p>"
                "</li>",
            )
            for item in advice["drop_clauses"]
        ]
        parts.append(f"<div class='groups'>{html_groups(entries)}</div>")
    parts.append("<h3>2. 需要完善信息</h3>")
    if advice["clarify"]:
        entries = [
            (
                item["rule"],
                "<li>"
                f"<p class='clause'>{esc(clause_plain(item['text']))}</p>"
                f"<p class='why'>{esc(item['status'])}：{esc(item['reason'])}</p>"
                "</li>",
            )
            for item in advice["clarify"]
        ]
        parts.append(f"<div class='groups'>{html_groups(entries)}</div>")
    else:
        parts.append("<p>没有缺少可判定信息的条款。</p>")
    if advice["still_fail"]:
        parts.append("<p class='lead'>下面条款已经注入，两组仍然不过。先确认不是 grader 误伤，再把必须出现的写法写进规则正文。</p>")
        entries = [
            (
                item["rule"],
                "<li>"
                f"<p class='clause'><code>{esc(item['id'])}</code> {esc(clause_plain(item['text']))}</p>"
                "</li>",
            )
            for item in advice["still_fail"]
        ]
        parts.append(f"<div class='groups'>{html_groups(entries)}</div>")
    return "".join(parts)


def render_advice_md(report: dict[str, Any]) -> list[str]:
    advice = improvement_advice(report)
    lines = [
        "## 建议改进",
        "",
        "只根据本轮已完成对照。整份规则的全部已测 case 都是「模型已会」时，才建议移出生成注入。其余「模型已会」的条款可以单独从强制里拿掉或降级。信息不足指条款缺少可判定的版本、阈值或条件，以及注入后两组仍然不过。",
        "",
        "### 1. 可以移除",
        "",
    ]
    if advice["skipped"]:
        for name, reason in advice["skipped"]:
            lines.append(f"- `{name}`：{reason}，占位文件可以从规则集里拿掉，或补上真正的强制条款后再测。")
    if advice["drop_rules"]:
        for item in advice["drop_rules"]:
            cases = "`、`".join(item["cases"])
            lines.append(
                f"- `{item['rule']}`：已测 case `{cases}` 都不注入规则也会通过。这份规则对生成没有增量，可以从注入里移除。"
            )
    else:
        lines.append("- 没有整份规则满足「全部已测 case 都是模型已会」。")
    if advice["drop_clauses"]:
        lines.append("")
        lines.append("同一份规则里仍有增量的条款要留着。下面这些条款无增量，可以单独删除或降为推荐：")
        lines.append("")
        for item in advice["drop_clauses"]:
            lines.append(f"- `{item['rule']}` / `{item['id']}`：{item['text']}")
    lines.extend(["", "### 2. 需要完善信息", ""])
    if advice["clarify"]:
        for item in advice["clarify"]:
            lines.append(
                f"- `{item['rule']}` {item['text']}（{item['status']}：{item['reason']}）"
            )
    else:
        lines.append("- 没有缺少可判定信息的条款。")
    if advice["still_fail"]:
        lines.append("")
        lines.append("下面条款已经注入，两组仍然不过。先确认不是 grader 误伤，再把必须出现的写法写进规则正文：")
        lines.append("")
        for item in advice["still_fail"]:
            lines.append(f"- `{item['rule']}` / `{item['id']}`：{item['text']}")
    lines.append("")
    return lines


def row_tone(row: dict[str, Any]) -> str:
    if row.get("kind") == "offtopic":
        return "offtopic"
    lift = int(row.get("lift") or 0)
    if lift > 0:
        return "up"
    if lift < 0:
        return "down"
    control = row.get("control") or {}
    treatment = row.get("treatment") or {}
    if control.get("pass") and treatment.get("pass"):
        return "known"
    return "miss"


def write_report_views(run_dir: Path, report: dict[str, Any]) -> None:
    md = render_report_md(report)
    page = render_report_html(report)
    (run_dir / "report.md").write_text(md, encoding="utf-8")
    (run_dir / "report.html").write_text(page, encoding="utf-8")
    latest_dir = EVAL_DIR / ".runs"
    latest_dir.mkdir(parents=True, exist_ok=True)
    (latest_dir / "latest-report.md").write_text(md, encoding="utf-8")
    (latest_dir / "latest-report.html").write_text(page, encoding="utf-8")


GLOSSARY = {
    "backend rules": "后端规则文件。评测的是 plugins/backend/rules 里的 .mdc 会不会改变生成结果。",
    "treatment": "实验组。同一道题，只把要测的那条规则放进工作区。",
    "control": "对照组。同一道题，不放规则，用来看模型本来会不会。",
    "lift": "增量。treatment 是否通过减去 control 是否通过。大于 0 表示注入规则后才合规。",
    "case": "一条评测题，包含提示语、要改的文件，以及通过条件。",
    "offtopic": "误触发检查。题目和规则无关，看注入规则后会不会把无关代码带偏。",
    "compliance": "合规对照。题目正是这条规则要约束的写法。",
    "grader": "自动打分器。用正则检查生成代码，不靠模型打分。",
    "must": "必须命中。生成代码里要匹配到这条正则，否则算没遵守。",
    "must_not": "禁止命中。生成代码里一旦匹配到这条正则，就算违规。",
    "untestable": "无法用一次生成判定。条款依赖运行时、流程或工具行为，不计入这次通过率。",
    "partial": "部分纳入。这条强制条款只测了其中能一次生成判定的部分。",
    "cursor-agent": "本机 Cursor Agent。在隔离工作区里按提示语写代码，不读取其他规则和记忆。",
}


def render_report_html(report: dict[str, Any]) -> str:
    summary = report["summary"]
    esc = html.escape

    def bang(term: str) -> str:
        return (
            f'<button type="button" class="bang" data-tip="{esc(GLOSSARY[term])}" '
            f'aria-label="{esc(term)} 的中文解释">!</button>'
        )

    def tip(term: str) -> str:
        return f'<span class="term">{esc(term)}{bang(term)}</span>'

    def explain_failure(failure: str) -> str:
        for key in ("must_not", "must"):
            prefix = key + " "
            if failure.startswith(prefix):
                return f"{tip(key)} <code>{esc(failure[len(prefix):])}</code>"
        return f"<code>{esc(failure)}</code>"

    def badge(passed: bool | None) -> str:
        if passed is None:
            return "<span class='badge'>缺失</span>"
        if passed:
            return "<span class='badge ok'>通过</span>"
        return "<span class='badge no'>未通过</span>"

    def card(label: str, value: str, tone: str = "") -> str:
        klass = f"card {tone}".strip()
        return f'<div class="{klass}"><span>{label}</span><strong>{esc(value)}</strong></div>'

    cards = "".join(
        [
            card(f"{tip('treatment')} 通过", f"{summary['treatment_pass']}/{summary['n']}", "up"),
            card(f"{tip('control')} 通过", f"{summary['control_pass']}/{summary['n']}"),
            card(f"平均 {tip('lift')}", f"{summary['mean_lift']:.2f}", "up" if summary["mean_lift"] > 0 else ""),
            card("规则有效", str(summary["effective"]), "up"),
            card("模型已会", str(summary["already_known"])),
            card("两组都不过", str(summary["no_effect"]), "miss" if summary["no_effect"] else ""),
            card("负向", str(summary["regression"]), "down" if summary["regression"] else ""),
            card(tip("offtopic"), f"{summary['offtopic_pass']}/{summary['offtopic_n']}", "offtopic"),
        ]
    )

    rule_rows = []
    for item in summary["by_rule"]:
        lift = float(item["mean_lift"])
        tone = "up" if lift > 0 else "down" if lift < 0 else ""
        rule_rows.append(
            "<tr>"
            f"<td><code>{esc(item['rule'])}</code></td>"
            f"<td class='num'>{item['n']}</td>"
            f"<td class='num'>{item['treatment_pass']}</td>"
            f"<td class='num'>{item['control_pass']}</td>"
            f"<td class='num {tone}'>{lift:.2f}</td>"
            "</tr>"
        )

    short_label = {
        "up": "规则有效",
        "known": "模型已会",
        "miss": "两组都不过",
        "down": "负向",
    }
    case_rows = []
    fail_blocks = []
    for row in report["cases"]:
        tone = row_tone(row)
        control_pass = row["control"]["pass"] if row.get("control") else None
        treat_pass = row["treatment"]["pass"] if row.get("treatment") else None
        lift = row.get("lift", "")
        if tone == "offtopic":
            label = "未带偏" if control_pass and treat_pass else "被带偏"
        else:
            label = short_label.get(tone, row.get("verdict") or "")
        kind_note = f" {tip(row['kind'])}" if row.get("kind") == "offtopic" else ""
        case_rows.append(
            f"<article class='case-row {tone}' data-tone='{tone}' data-id='{esc(row['id'])}' data-rule='{esc(row.get('rule') or '')}'>"
            f"<div class='case-id'><code>{esc(row['id'])}</code>{kind_note}</div>"
            f"<div><span class='pill {tone}' title='{esc(row.get('verdict') or '')}'>{esc(label)}</span></div>"
            f"<div class='pair'><span class='k'>{tip('control')}</span>{badge(control_pass)}</div>"
            f"<div class='pair'><span class='k'>{tip('treatment')}</span>{badge(treat_pass)}</div>"
            f"<div class='pair'><span class='k'>{tip('lift')}</span><strong>{esc(str(lift))}</strong></div>"
            f"<div class='case-rule'><code>{esc(row.get('rule') or '')}</code></div>"
            "</article>"
        )
        prompt = (row.get("prompt") or "").replace("\n", " ")
        arms = []
        for arm in ("control", "treatment"):
            data = row.get(arm)
            if not data or data.get("pass") or not data.get("failures"):
                continue
            items = "".join(f"<li>{explain_failure(failure)}</li>" for failure in data["failures"])
            arm_label = tip(arm) if arm in GLOSSARY else esc(arm)
            arms.append(f"<div class='arm'><h4>{arm_label}</h4><ul>{items}</ul></div>")
        if arms:
            fail_blocks.append(
                "<article class='fail'>"
                f"<h3><code>{esc(row['id'])}</code> <span class='pill {tone}'>{esc(label)}</span></h3>"
                f"<p>{esc(prompt)}</p>"
                f"<div class='arms'>{''.join(arms)}</div></article>"
            )
    if not fail_blocks:
        fail_blocks.append("<p>无 grader 失败项。</p>")

    clauses = report.get("clauses") or []
    covered = sum(1 for c in clauses if c.get("status") == "covered")
    partial = sum(1 for c in clauses if c.get("status") == "partial")
    untestable = [c for c in clauses if c.get("status") != "covered"]
    helped = [r["id"] for r in report["cases"] if row_tone(r) == "up"]
    no_effect = [r["id"] for r in report["cases"] if row_tone(r) == "miss"]
    worse = [r["id"] for r in report["cases"] if row_tone(r) == "down"]

    def names(ids: list[str], empty: str) -> str:
        if not ids:
            return esc(empty)
        return "、".join(f"<code>{esc(i)}</code>" for i in ids)

    clause_entries = []
    for clause in untestable:
        status = tip(clause["status"]) if clause.get("status") in GLOSSARY else esc(clause.get("status") or "")
        clause_entries.append(
            (
                clause.get("rule") or "",
                "<li>"
                f"<p class='clause'>{esc(clause_plain(clause.get('text') or ''))}</p>"
                f"<p class='why'>{status}：{esc(clause.get('reason') or '')}</p>"
                "</li>",
            )
        )
    skip_items = [
        f"<li><code>{esc(name)}</code>：{esc(reason)}</li>"
        for name, reason in report.get("skip_rules", SKIP_RULES).items()
    ]

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>backend rules 评测报告</title>
<style>
:root {{ color-scheme: light; --ink:#1c1917; --muted:#57534e; --line:#e7e5e4; --paper:#fafaf9; --up:#166534; --upbg:#f0fdf4; --down:#9f1239; --downbg:#fff1f2; --miss:#9a3412; --missbg:#fff7ed; --known:#44403c; --off:#1e3a8a; --offbg:#eff6ff; }}
* {{ box-sizing: border-box; }}
body {{ margin:0; font: 14px/1.6 ui-sans-serif, system-ui, "PingFang SC", "Hiragino Sans GB", "Noto Sans SC", sans-serif; color: var(--ink); background: var(--paper); }}
.toc {{ position: sticky; top: 0; z-index: 6; display: flex; gap: 6px; flex-wrap: wrap; align-items: center; padding: 10px 20px; background: rgba(250,250,249,.94); border-bottom: 1px solid var(--line); backdrop-filter: blur(8px); }}
.toc a {{ color: var(--ink); text-decoration: none; padding: 4px 10px; border-radius: 999px; }}
.toc a:hover {{ background: #fff; }}
main {{ max-width: 1120px; margin: 0 auto; padding: 28px 20px 72px; }}
h1 {{ font-size: 30px; line-height: 1.25; margin: 0 0 8px; letter-spacing: -0.02em; }}
h2 {{ font-size: 20px; margin: 40px 0 14px; padding-bottom: 8px; border-bottom: 1px solid var(--line); scroll-margin-top: 96px; }}
h3 {{ font-size: 15px; margin: 18px 0 8px; }}
.meta {{ color: var(--muted); margin: 0 0 20px; }}
.cards {{ display:grid; grid-template-columns: repeat(auto-fit, minmax(148px, 1fr)); gap: 10px; }}
.card {{ background:#fff; border:1px solid var(--line); border-radius: 12px; padding: 12px 14px; }}
.card span {{ display:block; color: var(--muted); font-size: 12px; }}
.card strong {{ font-size: 26px; font-variant-numeric: tabular-nums; letter-spacing: -0.03em; }}
.card.up strong {{ color: var(--up); }}
.card.down strong {{ color: var(--down); }}
.card.miss strong {{ color: var(--miss); }}
.card.offtopic strong {{ color: var(--off); }}
.wide {{ overflow-x: auto; }}
table {{ width:100%; border-collapse: separate; border-spacing: 0; background:#fff; border:1px solid var(--line); border-radius: 12px; }}
th, td {{ text-align:left; padding: 9px 12px; border-bottom: 1px solid var(--line); vertical-align: top; }}
tr:last-child td {{ border-bottom: 0; }}
th {{ font-size: 12px; color: var(--muted); font-weight: 600; background:#fff; }}
td.num, th.num {{ text-align:right; font-variant-numeric: tabular-nums; white-space: nowrap; }}
.case-list {{ display: grid; gap: 8px; }}
.case-row {{ display: grid; grid-template-columns: minmax(150px, 1.3fr) auto auto auto 3.2rem minmax(140px, 1.5fr); gap: 8px 12px; align-items: center; border: 1px solid var(--line); border-radius: 12px; padding: 8px 12px; background: #fff; }}
.case-row.up {{ background: var(--upbg); }}
.case-row.down {{ background: var(--downbg); }}
.case-row.miss {{ background: var(--missbg); }}
.case-row.offtopic {{ background: var(--offbg); }}
.pair {{ display: flex; flex-direction: column; align-items: flex-start; gap: 2px; }}
.pair strong {{ font-variant-numeric: tabular-nums; }}
.k {{ color: var(--muted); font-size: 11px; }}
.case-rule {{ justify-self: end; text-align: right; }}
@media (max-width: 900px) {{
  .case-row {{ grid-template-columns: 1fr auto; }}
  .case-rule {{ grid-column: 1 / -1; justify-self: start; text-align: left; }}
}}
tr.up td {{ background: var(--upbg); }}
tr.down td {{ background: var(--downbg); }}
tr.miss td {{ background: var(--missbg); }}
tr.offtopic td {{ background: var(--offbg); }}
tr.known td {{ background: #fff; }}
.up {{ color: var(--up); }}
.down {{ color: var(--down); }}
code {{ font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 12px; }}
.bar {{ display:flex; gap: 8px; flex-wrap: wrap; align-items: center; margin: 0 0 10px; }}
.bar input {{ flex: 1 1 220px; padding: 8px 10px; border:1px solid var(--line); border-radius: 8px; font: inherit; background:#fff; }}
.bar button {{ border:1px solid var(--line); background:#fff; border-radius: 999px; padding: 6px 12px; font: inherit; cursor: pointer; }}
.bar button.on {{ background: var(--ink); color: #fff; border-color: var(--ink); }}
.badge, .pill {{ display:inline-block; padding: 1px 8px; border-radius: 999px; font-size: 12px; line-height: 1.6; white-space: nowrap; background:#f5f5f4; }}
.badge.ok, .pill.up {{ background: var(--upbg); color: var(--up); }}
.badge.no, .pill.miss {{ background: var(--missbg); color: var(--miss); }}
.pill.down {{ background: var(--downbg); color: var(--down); }}
.pill.known {{ background:#f5f5f4; color: var(--known); }}
.pill.offtopic {{ background: var(--offbg); color: var(--off); }}
.fails {{ display:grid; gap: 12px; }}
.fail {{ background:#fff; border:1px solid var(--line); border-radius: 12px; padding: 14px 16px; }}
.fail h3 {{ margin: 0 0 6px; font-size: 15px; display:flex; gap: 8px; align-items: center; flex-wrap: wrap; }}
.fail p {{ margin: 0 0 10px; color: var(--muted); }}
.arms {{ display:grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 10px; }}
.arm {{ background: var(--missbg); border-radius: 10px; padding: 10px 12px; }}
.arm h4 {{ margin: 0 0 6px; font-size: 13px; }}
.arm ul {{ margin: 0; padding-left: 18px; }}
.facts {{ display:grid; gap: 10px; }}
.facts div {{ background:#fff; border:1px solid var(--line); border-radius: 12px; padding: 12px 14px; }}
.facts dt {{ color: var(--muted); font-size: 12px; }}
.facts dd {{ margin: 4px 0 0; }}
.groups {{ display:grid; gap: 12px; }}
.group {{ background:#fff; border:1px solid var(--line); border-radius: 12px; padding: 4px 16px 6px; }}
.group h3 {{ display:flex; align-items: baseline; gap: 8px; margin: 10px 0; }}
.group ul {{ list-style: none; margin: 0; padding: 0; }}
.group li {{ padding: 10px 0; border-top: 1px solid var(--line); }}
.clause {{ margin: 0; }}
.why, .note, .lead {{ color: var(--muted); }}
.why {{ margin: 4px 0 0; font-size: 13px; }}
.lead {{ margin: 14px 0 8px; }}
.count {{ color: var(--muted); font-size: 12px; font-weight: 500; }}
.callouts {{ display:grid; gap: 10px; }}
.callout {{ background:#fff; border:1px solid var(--line); border-left: 3px solid #a8a29e; border-radius: 12px; padding: 12px 14px; }}
.callout h4 {{ margin: 0 0 6px; font-size: 14px; }}
.callout p {{ margin: 0; }}
.term {{ display: inline-flex; align-items: center; gap: 4px; }}
.bang {{ width: 16px; height: 16px; padding: 0; border-radius: 50%; border: 1px solid var(--line); background: #fff; color: #b45309; font: 700 11px/16px ui-sans-serif, sans-serif; cursor: pointer; }}
.bang[aria-expanded="true"] {{ background: #1c1917; color: #fff; border-color: #1c1917; }}
#gloss {{ position: fixed; z-index: 20; max-width: 280px; margin: 0; padding: 8px 10px; border-radius: 8px; background: #1c1917; color: #fafaf9; font: 13px/1.45 ui-sans-serif, system-ui, sans-serif; box-shadow: 0 8px 24px rgba(0,0,0,.18); }}
</style>
</head>
<body>
<nav class="toc">
<a href="#overview">总览</a>
<a href="#rules">按规则</a>
<a href="#cases">逐条</a>
<a href="#fails">失败明细</a>
<a href="#effect">结论</a>
<a href="#gaps">未纳入</a>
<a href="#advice">建议改进</a>
</nav>
<main>
<header id="overview">
<h1>{tip("backend rules")} 评测报告</h1>
<p class="meta">生成时间（UTC）{esc(str(report.get("generated_at") or ""))} · 生成器 {tip("cursor-agent") if report.get("generator") == "cursor-agent" else esc(str(report.get("generator") or ""))}<br>{esc(str(report.get("run_dir") or ""))}</p>
</header>
<section class="cards">{cards}</section>
<h2 id="rules">按规则汇总</h2>
<div class="wide">
<table>
<thead><tr><th>规则</th><th class="num">{tip("case")}</th><th class="num">{tip("treatment")}</th><th class="num">{tip("control")}</th><th class="num">平均 {tip("lift")}</th></tr></thead>
<tbody>{"".join(rule_rows)}</tbody>
</table>
</div>
<h2 id="cases">逐条结果</h2>
<div class="bar">
<input id="q" type="search" placeholder="过滤 case 或规则" aria-label="过滤 case 或规则">
<button type="button" class="on" data-tone="all">全部</button>
<button type="button" data-tone="up">规则有效</button>
<button type="button" data-tone="known">模型已会</button>
<button type="button" data-tone="miss">两组都不过</button>
<button type="button" data-tone="down">负向</button>
<button type="button" data-tone="offtopic">offtopic</button>{bang("offtopic")}
<span id="shown" class="count"></span>
</div>
<div id="cases" class="case-list">{"".join(case_rows)}</div>
<h2 id="fails">失败明细</h2>
<div class="fails">{"".join(fail_blocks)}</div>
<h2 id="effect">规则是否帮助生成</h2>
<dl class="facts">
<div><dt>条款覆盖</dt><dd>强制条款 {len(clauses)} 条中，完整纳入 {covered} 条，部分纳入 {partial} 条，无法用一次生成判定 {len(clauses) - covered - partial} 条。</dd></div>
<div><dt>注入后才合规</dt><dd>{names(helped, "没有 case 表现出规则增量。")}</dd></div>
<div><dt>模型已会</dt><dd>模型在无规则时已经符合 {tip("grader")}：{summary["already_known"]} 条。这不能说明规则没用，只说明当前模型和任务下看不出增量。</dd></div>
<div><dt>两组都未通过</dt><dd>{names(no_effect, "无。")}</dd></div>
<div><dt>注入后更差</dt><dd>{names(worse, "无。")}</dd></div>
</dl>
<h2 id="gaps">未纳入或只部分纳入的强制条款</h2>
<div class="groups">{html_groups(clause_entries)}</div>
<h2 id="skip">跳过的规则</h2>
<ul>{"".join(skip_items)}</ul>
{render_advice_html(report)}
</main>
<p id="gloss" hidden></p>
<script>
const q = document.getElementById("q");
const rows = [...document.querySelectorAll("#cases [data-tone]")];
let tone = "all";
const shown = document.getElementById("shown");
function apply() {{
  const query = q.value.trim().toLowerCase();
  let visible = 0;
  for (const row of rows) {{
    const hitTone = tone === "all" || row.dataset.tone === tone;
    const blob = (row.dataset.id + " " + row.dataset.rule).toLowerCase();
    row.hidden = !(hitTone && blob.includes(query));
    if (!row.hidden) visible += 1;
  }}
  if (shown) shown.textContent = visible + " / " + rows.length;
}}
apply();
q.addEventListener("input", apply);
for (const button of document.querySelectorAll(".bar button[data-tone]")) {{
  button.addEventListener("click", () => {{
    tone = button.dataset.tone;
    for (const item of document.querySelectorAll(".bar button[data-tone]")) item.classList.toggle("on", item === button);
    apply();
  }});
}}
const gloss = document.getElementById("gloss");
let current = null;
document.addEventListener("click", (event) => {{
  const bang = event.target.closest(".bang");
  if (!bang) {{
    gloss.hidden = true;
    if (current) current.setAttribute("aria-expanded", "false");
    current = null;
    return;
  }}
  event.stopPropagation();
  if (bang === current && !gloss.hidden) {{
    gloss.hidden = true;
    bang.setAttribute("aria-expanded", "false");
    current = null;
    return;
  }}
  if (current) current.setAttribute("aria-expanded", "false");
  current = bang;
  bang.setAttribute("aria-expanded", "true");
  gloss.textContent = bang.dataset.tip;
  gloss.hidden = false;
  const rect = bang.getBoundingClientRect();
  const width = Math.min(280, window.innerWidth - 16);
  gloss.style.maxWidth = width + "px";
  gloss.style.left = Math.max(8, Math.min(rect.left, window.innerWidth - width - 8)) + "px";
  gloss.style.top = (rect.bottom + 6) + "px";
}});
</script>
</body>
</html>
"""


def write_report(run_dir: Path, rows: list[dict[str, Any]], *, generator: str) -> dict[str, Any]:
    summary = summarize_rows(rows)
    report = {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "generator": generator,
        "run_dir": str(run_dir),
        "cases": rows,
        "summary": summary,
        "clauses": load_clauses(),
        "skip_rules": SKIP_RULES,
        "treatment_pass": summary["treatment_pass"],
        "control_pass": summary["control_pass"],
        "n": summary["n"],
        "mean_lift": summary["mean_lift"],
    }
    (run_dir / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    write_report_views(run_dir, report)
    return report


def cmd_grade(run_dir: Path, case_id: str | None = None) -> int:
    rows = collect_grade_rows(run_dir)
    if not rows:
        print(f"工作区没有可评测 case：{run_dir}", file=sys.stderr)
        return 2
    keys = ("id", "kind", "control", "treatment", "lift", "verdict")
    for row in rows:
        print(json.dumps({k: row[k] for k in keys if k in row}, ensure_ascii=False))
    report = write_report(run_dir, rows, generator="cursor-agent")
    summary = report["summary"]
    print(
        f"treatment {summary['treatment_pass']}/{summary['n']}  "
        f"control {summary['control_pass']}/{summary['n']}  "
        f"mean_lift={summary['mean_lift']:.2f}"
    )
    print(f"报告 {run_dir / 'report.md'}")
    print(f"HTML {run_dir / 'report.html'}")
    return 0


def cmd_report(run_dir: Path) -> int:
    json_path = run_dir / "report.json"
    if json_path.is_file():
        report = json.loads(json_path.read_text(encoding="utf-8"))
        if "summary" not in report:
            return cmd_grade(run_dir)
        write_report_views(run_dir, report)
        print(f"已根据 report.json 重写 {run_dir / 'report.md'} 和 {run_dir / 'report.html'}")
        return 0
    return cmd_grade(run_dir)


def run_agent_once(
    arm_dir: Path,
    prompt: str,
    *,
    cmd: list[str],
    timeout: int,
    dry_run: bool,
    env: dict[str, str],
) -> dict[str, Any]:
    staged = stage_arm(arm_dir)
    leaked = ancestor_rule_hits(staged)
    argv = [*cmd, "-p", "--yolo", "--trust", "--model", "auto", "--workspace", str(staged), prompt]
    if dry_run:
        print("DRY-RUN", "cwd=" + str(staged), "config=" + env["CURSOR_CONFIG_DIR"], argv[:6], "...")
        shutil.rmtree(staged, ignore_errors=True)
        return {"success": True, "dry_run": True, "cwd": str(staged)}
    log_path = arm_dir / "agent.log"
    try:
        with log_path.open("w", encoding="utf-8") as log_f:
            log_f.write(f"[CMD] {argv}\n[CWD] {staged}\n[CONFIG] {env['CURSOR_CONFIG_DIR']}\n")
            log_f.write("[ISOLATION] 空 HOME，不加载用户规则、插件、skills、MCP 与会话笔记\n")
            if leaked:
                log_f.write("[ISOLATION] 父目录仍有规则：\n")
                for hit in leaked:
                    log_f.write(f"  {hit}\n")
            log_f.write("\n")
            log_f.flush()
            try:
                completed = subprocess.run(
                    argv,
                    cwd=staged,
                    env=env,
                    stdout=log_f,
                    stderr=subprocess.STDOUT,
                    timeout=timeout,
                    check=False,
                )
            except subprocess.TimeoutExpired:
                log_f.flush()
                sync_arm(staged, arm_dir)
                log_f.write("\n[TIMEOUT]\n[EXIT] -1\n")
                return {"success": False, "reason": "timeout", "log": str(log_path)}
            except FileNotFoundError as exc:
                return {"success": False, "reason": str(exc)}
            log_f.flush()
            sync_arm(staged, arm_dir)
            log_f.write(f"\n[EXIT] {completed.returncode}\n")
        return {
            "success": completed.returncode == 0,
            "exit_code": completed.returncode,
            "log": str(log_path),
        }
    finally:
        shutil.rmtree(staged, ignore_errors=True)


def arm_already_done(arm_dir: Path) -> bool:
    log_path = arm_dir / "agent.log"
    if not log_path.is_file():
        return False
    text = log_path.read_text(encoding="utf-8", errors="replace")
    return "[EXIT] 0" in text


def cmd_agent(
    out: Path,
    *,
    case_id: str | None,
    arms: str,
    timeout: int,
    dry_run: bool,
    jobs: int = 4,
    resume: bool = False,
) -> int:
    cmd = resolve_agent_cmd()
    if not cmd and not dry_run:
        print("未找到 Cursor Agent CLI（`agent` 或 `cursor agent`）。可先 --dry-run，或手工打开各 arm 目录把 PROMPT.md 交给 Agent。", file=sys.stderr)
        return 2
    if not cmd:
        cmd = ["agent"]
    agent_home = Path(tempfile.mkdtemp(prefix="backend-rule-eval-home-", dir=clean_stage_root()))
    try:
        return _cmd_agent_in_home(
            out,
            agent_home=agent_home,
            cmd=cmd,
            case_id=case_id,
            arms=arms,
            timeout=timeout,
            dry_run=dry_run,
            jobs=jobs,
            resume=resume,
        )
    finally:
        shutil.rmtree(agent_home, ignore_errors=True)


def _cmd_agent_in_home(
    out: Path,
    *,
    agent_home: Path,
    cmd: list[str],
    case_id: str | None,
    arms: str,
    timeout: int,
    dry_run: bool,
    jobs: int,
    resume: bool,
) -> int:
    env = make_agent_env(agent_home)
    cases = load_cases()
    if case_id:
        cases = [c for c in cases if c["id"] == case_id]
        if not cases:
            print(f"未知 case: {case_id}", file=sys.stderr)
            return 2
    wanted = ("control", "treatment") if arms == "both" else (arms,)
    pending: list[tuple[str, str, Path, str]] = []
    errors = 0
    for case in cases:
        for arm in wanted:
            arm_dir = out / case["id"] / arm
            if not arm_dir.is_dir():
                print(f"缺少工作区 {arm_dir}，请先 prepare", file=sys.stderr)
                errors += 1
                continue
            if resume and arm_already_done(arm_dir):
                print(f"跳过已完成 {case['id']}/{arm}", flush=True)
                continue
            prompt = (arm_dir / "PROMPT.md").read_text(encoding="utf-8")
            pending.append((case["id"], arm, arm_dir, prompt))

    stop = threading.Event()

    def run_item(item: tuple[str, str, Path, str]) -> dict[str, Any]:
        cid, arm, arm_dir, prompt = item
        if stop.is_set():
            return {"id": cid, "arm": arm, "success": False, "reason": "stopped"}
        print(f"Agent {cid}/{arm} ...", flush=True)
        result = run_agent_once(arm_dir, prompt, cmd=cmd, timeout=timeout, dry_run=dry_run, env=env)
        payload = {"id": cid, "arm": arm, **result}
        print(json.dumps(payload, ensure_ascii=False), flush=True)
        log_file = result.get("log")
        if log_file and Path(str(log_file)).is_file():
            log_text = Path(str(log_file)).read_text(encoding="utf-8", errors="replace")
            if "Authentication required" in log_text:
                stop.set()
                payload["auth_required"] = True
        return payload

    workers = 1 if jobs < 1 else jobs
    results: list[dict[str, Any]] = []
    if workers == 1 or len(pending) <= 1:
        results = [run_item(item) for item in pending]
    else:
        print(f"并发 {workers} 个子 Agent，待跑 {len(pending)} 组", flush=True)
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = [pool.submit(run_item, item) for item in pending]
            for future in as_completed(futures):
                results.append(future.result())
    if any(item.get("auth_required") for item in results):
        print(
            "Cursor Agent CLI 未登录。桌面端登录不够，请在本机终端执行：\n"
            "  agent login\n"
            "或设置环境变量 CURSOR_API_KEY 后再跑。",
            file=sys.stderr,
        )
        return 2
    errors += sum(1 for item in results if not item.get("success"))
    if dry_run:
        return 0
    grade_code = cmd_grade(out, case_id)
    if errors:
        print(f"Agent 有 {errors} 次未成功结束；已根据现有文件生成报告。")
        return 1
    return grade_code


def run_one_arm(
    case: dict[str, Any],
    *,
    with_rule: bool,
    dest: Path,
    model: str,
    base_url: str,
    api_key: str,
) -> list[str]:
    content = chat_completion(
        build_system_prompt(case, with_rule=with_rule),
        build_user_prompt(case),
        model=model,
        base_url=base_url,
        api_key=api_key,
    )
    files = parse_files(content, case["path"])
    write_files(dest, files)
    (dest / "raw.md").write_text(content, encoding="utf-8")
    return grade_text(concat_files(files), case)


def cmd_generate(out: Path, *, model: str, base_url: str, api_key: str, case_id: str | None) -> int:
    if not api_key:
        print("缺少 RULE_EVAL_API_KEY。主路径请用 prepare + agent + grade。", file=sys.stderr)
        return 2
    cases = load_cases()
    if case_id:
        cases = [c for c in cases if c["id"] == case_id]
        if not cases:
            print(f"未知 case: {case_id}", file=sys.stderr)
            return 2
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_dir = out / stamp
    run_dir.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, Any]] = []
    for case in cases:
        cid = case["id"]
        print(f"生成 {cid} ...")
        control_fail = run_one_arm(
            case,
            with_rule=False,
            dest=run_dir / cid / "control",
            model=model,
            base_url=base_url,
            api_key=api_key,
        )
        treat_fail = run_one_arm(
            case,
            with_rule=True,
            dest=run_dir / cid / "treatment",
            model=model,
            base_url=base_url,
            api_key=api_key,
        )
        row = {
            "id": cid,
            "kind": case.get("kind", "compliance"),
            "control": {"pass": not control_fail, "failures": control_fail},
            "treatment": {"pass": not treat_fail, "failures": treat_fail},
            "lift": int(not treat_fail) - int(not control_fail),
        }
        rows.append(enrich_row(row, case))
        print(json.dumps({k: rows[-1][k] for k in ("id", "kind", "control", "treatment", "lift", "verdict")}, ensure_ascii=False))
    report = write_report(run_dir, rows, generator=f"openai:{model}")
    print(f"mean_lift={report['mean_lift']:.2f} 报告 {run_dir / 'report.md'}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="提示语集 + Cursor Agent + grader 评测 backend rules")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("self-test", help="校验提示语文件与 golden grader")

    p_prep = sub.add_parser("prepare", help="为每个提示语准备 control/treatment 隔离工作区")
    p_prep.add_argument("--out", type=Path, default=EVAL_DIR / ".runs" / "workspaces")
    p_prep.add_argument("--case", dest="case_id", default=None)
    p_mat = sub.add_parser("materialize", help="prepare 的别名")
    p_mat.add_argument("--out", type=Path, default=EVAL_DIR / ".runs" / "workspaces")
    p_mat.add_argument("--case", dest="case_id", default=None)

    p_agent = sub.add_parser("agent", help="在已准备工作区用 Cursor Agent 执行 PROMPT.md")
    p_agent.add_argument("--out", type=Path, default=EVAL_DIR / ".runs" / "workspaces")
    p_agent.add_argument("--case", dest="case_id", default=None)
    p_agent.add_argument("--arm", choices=("both", "control", "treatment"), default="both")
    p_agent.add_argument("--timeout", type=int, default=600)
    p_agent.add_argument("--jobs", type=int, default=4, help="并发子 Agent 数")
    p_agent.add_argument("--resume", action="store_true", help="跳过日志里已有 [EXIT] 0 的对照")
    p_agent.add_argument("--dry-run", action="store_true")

    p_gen = sub.add_parser("generate", help="备用：OpenAI 兼容接口生成（不经过 Cursor Agent）")
    p_gen.add_argument("--out", type=Path, default=EVAL_DIR / ".runs")
    p_gen.add_argument("--model", default=os.environ.get("RULE_EVAL_MODEL", "gpt-4.1"))
    p_gen.add_argument("--base-url", default=os.environ.get("RULE_EVAL_API_BASE", "https://api.openai.com"))
    p_gen.add_argument("--api-key", default=os.environ.get("RULE_EVAL_API_KEY", ""))
    p_gen.add_argument("--case", dest="case_id", default=None)

    p_grade = sub.add_parser("grade", help="对 Agent 生成后的目录打分并写出 report.md")
    p_grade.add_argument("run_dir", type=Path)

    p_report = sub.add_parser("report", help="根据已有结果重写 Markdown 报告")
    p_report.add_argument("run_dir", type=Path)

    args = parser.parse_args(argv)
    if args.cmd == "self-test":
        return cmd_self_test()
    if args.cmd in {"prepare", "materialize"}:
        return cmd_prepare(args.out, args.case_id)
    if args.cmd == "agent":
        return cmd_agent(
            args.out,
            case_id=args.case_id,
            arms=args.arm,
            timeout=args.timeout,
            dry_run=args.dry_run,
            jobs=args.jobs,
            resume=args.resume,
        )
    if args.cmd == "generate":
        return cmd_generate(
            args.out,
            model=args.model,
            base_url=args.base_url,
            api_key=args.api_key,
            case_id=args.case_id,
        )
    if args.cmd == "grade":
        return cmd_grade(args.run_dir)
    if args.cmd == "report":
        return cmd_report(args.run_dir)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
