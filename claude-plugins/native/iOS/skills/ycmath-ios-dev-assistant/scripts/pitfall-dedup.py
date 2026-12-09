#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""踩坑库查重辅助：按关键词扫 ui/biz 文档，建议 add / update / skip。

用法：
  python3 pitfall-dedup.py --doc ui --query "100%- height 减法"
  python3 pitfall-dedup.py --doc biz --query "SwiftRouterClass"
  python3 pitfall-dedup.py --doc ui --next-id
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
    "ui": re.compile(r"^## (PIT-UI-(\d+))｜", re.M),
    "biz": re.compile(r"^## (PIT-BIZ-(\d+))｜", re.M),
}


def tokenize(q: str) -> list[str]:
    parts = re.split(r"[\s,，、|/]+", q.strip().lower())
    return [p for p in parts if len(p) >= 2]


def split_entries(text: str, kind: str) -> list[tuple[str, str, str]]:
    """Return list of (id, title, body)."""
    pat = ID_RE[kind]
    matches = list(pat.finditer(text))
    out = []
    for i, m in enumerate(matches):
        start = m.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        block = text[start:end]
        title_line = block.splitlines()[0]
        title = title_line.split("｜", 1)[-1].strip() if "｜" in title_line else title_line
        out.append((m.group(1), title, block))
    return out


def score(query_tokens: list[str], body: str) -> int:
    low = body.lower()
    return sum(1 for t in query_tokens if t in low)


def next_id(kind: str, text: str) -> str:
    nums = [int(m.group(2)) for m in ID_RE[kind].finditer(text)]
    n = max(nums) + 1 if nums else 1
    prefix = "PIT-UI" if kind == "ui" else "PIT-BIZ"
    return f"{prefix}-{n:03d}"


def main() -> int:
    ap = argparse.ArgumentParser(description="YCMath pitfall dedup helper")
    ap.add_argument("--doc", choices=("ui", "biz"), required=True)
    ap.add_argument("--query", default="", help="关键词，空格分隔")
    ap.add_argument("--next-id", action="store_true", help="只打印建议新 ID")
    ap.add_argument("--threshold", type=int, default=2, help="命中词数阈值，默认 2")
    args = ap.parse_args()

    path = DOCS[args.doc]
    if not path.exists():
        print(f"missing: {path}", file=sys.stderr)
        return 1
    text = path.read_text(encoding="utf-8")

    if args.next_id:
        print(next_id(args.doc, text))
        return 0

    tokens = tokenize(args.query)
    if not tokens:
        print("需要 --query 关键词，或使用 --next-id", file=sys.stderr)
        return 2

    entries = split_entries(text, args.doc)
    hits = []
    for eid, title, body in entries:
        s = score(tokens, body)
        if s >= args.threshold:
            hits.append((s, eid, title))

    hits.sort(key=lambda x: (-x[0], x[1]))
    print(f"doc={path.name} query={tokens!r} entries={len(entries)}")
    if not hits:
        print(f"decision=ADD suggested_id={next_id(args.doc, text)}")
        print("reason=无足够相近条目")
        return 0

    print("matches:")
    for s, eid, title in hits[:5]:
        print(f"  score={s} {eid}｜{title}")
    top = hits[0]
    if top[0] >= max(args.threshold + 1, len(tokens)):
        print(f"decision=UPDATE target={top[1]}")
        print("reason=高度重合，合并案例到旧条，勿新开")
    elif top[0] >= args.threshold:
        print(f"decision=REVIEW target={top[1]} suggested_id={next_id(args.doc, text)}")
        print("reason=部分重合：确认同根因则 UPDATE，不同根因则 ADD")
    return 0


if __name__ == "__main__":
    sys.exit(main())
