#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""踩坑库检索：写完代码后，用编译/逻辑错误关键词匹配 pitfalls，输出可套用的正确写法。

用法：
  python3 pitfall-search.py --error '100%- navH bottomH contentHost 高度'
  python3 pitfall-search.py --error-file /tmp/build.log
  python3 pitfall-search.py --error 'SwiftRouterClass' --doc biz
  python3 pitfall-search.py --list-ids
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PITFALLS = ROOT / "references" / "pitfalls"
DOCS = {
    "ui": PITFALLS / "ui-pitfalls.md",
    "biz": PITFALLS / "biz-pitfalls.md",
}
ID_RE = {
    "ui": re.compile(r"^## (PIT-UI-(\d+))｜(.+)$", re.M),
    "biz": re.compile(r"^## (PIT-BIZ-(\d+))｜(.+)$", re.M),
}
CORRECT_RE = re.compile(
    r"### 正确写法\s*\n+(.*?)(?=\n### |\n## |\Z)",
    re.S,
)
WRONG_RE = re.compile(
    r"### 错误写法\s*\n+(.*?)(?=\n### |\n## |\Z)",
    re.S,
)
CODE_RE = re.compile(r"```(?:swift|objc|m|json)?\n(.*?)```", re.S)


def tokenize(q: str) -> list[str]:
    # 保留 100%- 这类符号片段
    parts = re.split(r"[\s,，、|/；;]+", q.strip().lower())
    out = []
    for p in parts:
        p = p.strip("`'\"()[]{}")
        if len(p) >= 2:
            out.append(p)
        # 从 error: path.swift:12: error: xxx 抽词
        for m in re.finditer(r"[a-zA-Z_]{3,}|[\u4e00-\u9fff]{2,}", p):
            t = m.group(0).lower()
            if t not in out and len(t) >= 2:
                out.append(t)
    # 去重保序
    seen = set()
    uniq = []
    for t in out:
        if t not in seen:
            seen.add(t)
            uniq.append(t)
    return uniq


def split_entries(text: str, kind: str) -> list[tuple[str, str, str]]:
    pat = ID_RE[kind]
    matches = list(pat.finditer(text))
    out = []
    for i, m in enumerate(matches):
        start = m.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        block = text[start:end]
        out.append((m.group(1), m.group(3).strip(), block))
    return out


def score(tokens: list[str], body: str) -> int:
    low = body.lower()
    s = 0
    for t in tokens:
        if t in low:
            s += 2 if len(t) >= 4 else 1
    # 错误写法代码块命中加权
    wrong = WRONG_RE.search(body)
    if wrong:
        wlow = wrong.group(1).lower()
        for t in tokens:
            if t in wlow:
                s += 2
    return s


def extract_correct(body: str) -> str:
    m = CORRECT_RE.search(body)
    if not m:
        return "(无「正确写法」小节，请打开原文)"
    return m.group(1).strip()


def load_all(kinds: list[str]) -> list[tuple[str, str, str, str]]:
    """(kind, id, title, body)"""
    rows = []
    for kind in kinds:
        path = DOCS[kind]
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        for eid, title, body in split_entries(text, kind):
            rows.append((kind, eid, title, body))
    return rows


def main() -> int:
    ap = argparse.ArgumentParser(description="YCMath pitfall search for auto-fix")
    ap.add_argument("--error", default="", help="编译/逻辑错误描述或日志片段")
    ap.add_argument("--error-file", default="", help="错误日志文件路径")
    ap.add_argument("--doc", choices=("ui", "biz", "all"), default="all")
    ap.add_argument("--threshold", type=int, default=2)
    ap.add_argument("--top", type=int, default=3)
    ap.add_argument("--list-ids", action="store_true")
    args = ap.parse_args()

    kinds = ["ui", "biz"] if args.doc == "all" else [args.doc]
    rows = load_all(kinds)

    if args.list_ids:
        for kind, eid, title, _ in rows:
            print(f"{eid}｜{title}  [{kind}]")
        return 0

    err = args.error
    if args.error_file:
        p = Path(args.error_file)
        if not p.exists():
            print(f"missing error file: {p}", file=sys.stderr)
            return 1
        err = (err + "\n" + p.read_text(encoding="utf-8", errors="ignore"))[-8000:]

    tokens = tokenize(err)
    if not tokens:
        print("需要 --error 或 --error-file", file=sys.stderr)
        return 2

    hits = []
    for kind, eid, title, body in rows:
        s = score(tokens, body)
        if s >= args.threshold:
            hits.append((s, kind, eid, title, body))
    hits.sort(key=lambda x: (-x[0], x[2]))

    print(f"mode=search tokens={tokens[:24]!r} candidates={len(rows)} hits={len(hits)}")
    if not hits:
        print("decision=NO_MATCH")
        print("action=按编译信息常规修复；修完后走踩坑入库钩子评估是否新增")
        return 0

    print("decision=APPLY_PITFALL")
    for s, kind, eid, title, body in hits[: args.top]:
        print("---")
        print(f"match score={s} {eid}｜{title} [{kind}]")
        print("fix_hint:")
        print(extract_correct(body))
        print(f"source=~/.cursor/plugins/local/ycmath-ios/skills/ycmath-ios-dev-assistant/references/pitfalls/{kind}-pitfalls.md")
    print("---")
    print("action=优先按最高分条目的正确写法修改本次相关代码，再复编译验证")
    return 0


if __name__ == "__main__":
    sys.exit(main())
