"""Gemini CLI extension adapter."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from packaging.adapters.base import BaseAdapter
from packaging.core import (
    AGENT_ROOTS,
    command_stem,
    markdown_command_to_toml,
    package_identity,
    plugin_source_dir,
    write_json,
)
class GeminiAdapter(BaseAdapter):
    agent = "gemini"

    def sync(self, name: str) -> Path:
        target = self._prepare_target(name)
        for component in (
            "skills",
            "commands",
            "scripts",
            "references",
            "assets",
            "rules",
            "hooks",
        ):
            path = target / component
            if path.exists():
                shutil.rmtree(path)
        gemini_md = target / "GEMINI.md"
        if gemini_md.exists():
            gemini_md.unlink()

        self._copy_skills(name, target)
        self._copy_optional_dirs(name, target, ("scripts", "references", "assets"))

        source_commands = plugin_source_dir(name) / "commands"
        if source_commands.is_dir() and any(source_commands.glob("*.md")):
            dest = self._reset_component(target, "commands")
            for path in sorted(source_commands.glob("*.md")):
                content = path.read_text(encoding="utf-8")
                toml = markdown_command_to_toml(content, command_stem(path))
                (dest / f"{command_stem(path)}.toml").write_text(toml, encoding="utf-8")

        manifest = self._cursor_meta(name)
        identity = package_identity(name)
        extension: dict = {
            "name": identity,
            "version": manifest.get("version", "0.0.0"),
            "description": manifest.get("description")
            or manifest.get("displayName")
            or identity,
        }
        source = plugin_source_dir(name)
        mcp_src = source / "mcp.json"
        if mcp_src.is_file():
            mcp_data = json.loads(mcp_src.read_text(encoding="utf-8"))
            if isinstance(mcp_data, dict) and mcp_data.get("mcpServers"):
                extension["mcpServers"] = mcp_data["mcpServers"]
            elif isinstance(mcp_data, dict):
                extension["mcpServers"] = mcp_data
        write_json(target / "gemini-extension.json", extension)

        root = AGENT_ROOTS["gemini"]
        root.mkdir(parents=True, exist_ok=True)
        readme = root / "README.md"
        if not readme.exists():
            readme.write_text(
                "# gemini-plugins\n\n"
                "> 生成物，已入库。禁止手改。规范只改 `plugins/`，再 "
                "`python3 packaging/cli.py sync --agent gemini`。见仓库根 `AGENTS.md`。\n\n"
                "Gemini CLI extensions projected from `plugins/`.\n"
                "Install example: `gemini extensions install ./gemini-plugins/<plugin>`.\n",
                encoding="utf-8",
            )
        return target

    def validate(self, name: str) -> list[str]:
        target = self.target_dir(name)
        errors: list[str] = []
        ext_path = target / "gemini-extension.json"
        if not ext_path.is_file():
            return [f"{ext_path}: missing gemini-extension.json"]
        try:
            extension = json.loads(ext_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            return [f"{ext_path}: invalid JSON ({exc})"]
        expected_name = package_identity(name)
        if extension.get("name") != expected_name:
            errors.append(f"{ext_path}: name must be {expected_name}")
        skills = target / "skills"
        if skills.is_dir() and not any(skills.rglob("SKILL.md")):
            errors.append(f"{skills}: no SKILL.md found")
        source_commands = plugin_source_dir(name) / "commands"
        if source_commands.is_dir():
            for path in sorted(source_commands.glob("*.md")):
                expected = target / "commands" / f"{command_stem(path)}.toml"
                if not expected.is_file():
                    errors.append(
                        f"{expected}: missing TOML projection (conversion must not drop commands)"
                    )
                else:
                    text = expected.read_text(encoding="utf-8")
                    if "prompt" not in text:
                        errors.append(f"{expected}: missing prompt field")
        if (target / ".cursor-plugin").exists():
            errors.append(f"{target}: must not contain .cursor-plugin")
        errors.extend(self._validate_skills_match_source(name, target))
        errors.extend(self._validate_no_hooks(target, extension))
        return errors

    def _validate_no_hooks(self, target: Path, extension: dict) -> list[str]:
        errors: list[str] = []
        if extension.get("contextFileName"):
            errors.append(
                f"{target / 'gemini-extension.json'}: remove contextFileName; "
                "rules ship as skills"
            )
        for forbidden in (
            target / "GEMINI.md",
            target / "hooks",
            target / "rules",
            target / "scripts" / "onion-rules.js",
        ):
            if forbidden.exists():
                errors.append(
                    f"{forbidden}: Gemini packages deliver rules as skills, not hooks"
                )
        return errors
