#!/usr/bin/env python3
"""Send an iOS Meegle bug-fix result to a Feishu bot webhook."""

import argparse
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True)
    parser.add_argument("--id", required=True)
    parser.add_argument("--title", required=True)
    parser.add_argument("--status", required=True)
    parser.add_argument("--repo", default="-")
    parser.add_argument("--branch", default="-")
    parser.add_argument("--mr", default="-")
    parser.add_argument("--note", default="")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    config = json.loads(Path(args.config).expanduser().read_text())
    webhook = config.get("feishu_bot_webhook", "").strip()
    if not webhook:
        print("Feishu bot notification skipped: feishu_bot_webhook is empty", file=sys.stderr)
        return 2

    lines = [
        "iOS Meegle 缺陷修复结果",
        f"状态：{args.status}",
        f"缺陷：{args.id} {args.title}",
        f"仓库：{args.repo}",
        f"分支：{args.branch}",
        f"MR：{args.mr}",
    ]
    if args.note:
        lines.append(f"说明：{args.note}")

    payload = json.dumps(
        {"msg_type": "text", "content": {"text": "\n".join(lines)}},
        ensure_ascii=False,
    ).encode("utf-8")
    request = urllib.request.Request(
        webhook,
        data=payload,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            result = json.loads(response.read())
    except (urllib.error.URLError, json.JSONDecodeError) as error:
        print(f"Feishu bot notification failed: {error}", file=sys.stderr)
        return 1

    if result.get("code") != 0:
        print(
            f"Feishu bot notification failed: code={result.get('code')} "
            f"msg={result.get('msg')}",
            file=sys.stderr,
        )
        return 1

    print("Feishu bot notification sent")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
