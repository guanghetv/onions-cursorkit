"""OpenCode plugin adapter."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from packaging.adapters.base import BaseAdapter
from packaging.core import (
    AGENT_ROOTS,
    package_identity,
    plugin_source_dir,
    write_json,
)
class OpenCodeAdapter(BaseAdapter):
    agent = "opencode"

    def sync(self, name: str) -> Path:
        target = self._prepare_target(name)
        for component in (
            "skills",
            "commands",
            "rules",
            "scripts",
            "references",
            "assets",
            "plugins",
        ):
            path = target / component
            if path.exists():
                shutil.rmtree(path)
        for leftover in ("mcp.json", ".mcp.json", "opencode.json"):
            path = target / leftover
            if path.is_file():
                path.unlink()

        self._copy_skills(name, target)
        self._copy_commands_md(name, target)
        self._copy_optional_dirs(name, target, ("scripts", "references", "assets"))

        source = plugin_source_dir(name)
        if (source / "mcp.json").is_file():
            shutil.copy2(source / "mcp.json", target / "mcp.json")

        manifest = self._cursor_meta(name)
        identity = package_identity(name)
        meta = {
            "name": identity,
            "version": manifest.get("version", "0.0.0"),
            "description": manifest.get("description")
            or manifest.get("displayName")
            or identity,
        }
        write_json(target / "opencode.plugin.json", meta)

        root = AGENT_ROOTS["opencode"]
        root.mkdir(parents=True, exist_ok=True)
        readme = root / "README.md"
        readme.write_text(
                "# opencode-plugins\n\n"
                "> 生成物，已入库。禁止手改。规范只改 `plugins/`，再 "
                "`python3 packaging/cli.py sync --agent opencode`。见仓库根 `AGENTS.md`。\n\n"
                "OpenCode plugin directories projected from `plugins/`.\n"
                "Rules ship as `skills/`. Do not add an onion-rules plugin.\n",
                encoding="utf-8",
            )
        return target

    def validate(self, name: str) -> list[str]:
        target = self.target_dir(name)
        errors: list[str] = []
        meta_path = target / "opencode.plugin.json"
        if not meta_path.is_file():
            return [f"{meta_path}: missing OpenCode plugin metadata"]
        try:
            json.loads(meta_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            return [f"{meta_path}: invalid JSON ({exc})"]
        skills = target / "skills"
        if skills.is_dir() and not any(skills.rglob("SKILL.md")):
            errors.append(f"{skills}: no SKILL.md found")
        source_commands = plugin_source_dir(name) / "commands"
        if source_commands.is_dir() and any(source_commands.glob("*.md")):
            commands = target / "commands"
            if not commands.is_dir():
                errors.append(f"{commands}: missing commands projection")
            else:
                for path in source_commands.glob("*.md"):
                    if not (commands / path.name).is_file():
                        errors.append(f"{commands / path.name}: missing")
        if (target / ".cursor-plugin").exists():
            errors.append(f"{target}: must not contain .cursor-plugin")
        errors.extend(self._validate_skills_match_source(name, target))
        errors.extend(self._validate_no_hooks(target))
        return errors

    def _validate_no_hooks(self, target: Path) -> list[str]:
        errors: list[str] = []
        for forbidden in (
            target / "opencode.json",
            target / "plugins" / "onion-rules",
            target / "rules",
        ):
            if forbidden.exists():
                errors.append(
                    f"{forbidden}: OpenCode packages deliver rules as skills, not hooks"
                )
        return errors
