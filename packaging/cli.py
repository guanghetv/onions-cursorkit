#!/usr/bin/env python3
"""CLI for multi-agent plugin packaging."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Allow `python3 packaging/cli.py` from repo root without installing a package.
REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from packaging.project import check, pack, sync  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Sync, check, and pack Cursor plugins for Claude/Pi/OpenCode/Gemini/Agent Plugins"
    )
    parser.add_argument(
        "command",
        choices=("sync", "check", "pack"),
        help="sync updates locks and projections; check validates; pack builds artifacts",
    )
    parser.add_argument(
        "--agent",
        default="all",
        help="claude|pi|opencode|gemini|agent-plugins|all (default: all)",
    )
    parser.add_argument(
        "--plugin",
        default="all",
        help="marketplace plugin name or all (default: all)",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="all plugins for the selected --agent (does not override --agent)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="optional pack output path",
    )
    args = parser.parse_args(argv)

    # --all only expands plugins. Never override an explicit --agent.
    agent = args.agent
    plugin = "all" if args.all else args.plugin

    try:
        if args.command == "sync":
            for line in sync(agent=agent, plugin=plugin):
                print(line)
            return 0
        if args.command == "check":
            errors = check(agent=agent, plugin=plugin)
            if errors:
                for error in errors:
                    print(f"[error] {error}", file=sys.stderr)
                return 1
            print("[check] ok")
            return 0
        for line in pack(agent=agent, plugin=plugin, output=args.output):
            print(line)
        return 0
    except (OSError, ValueError, RuntimeError, json.JSONDecodeError) as exc:
        print(f"[error] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
