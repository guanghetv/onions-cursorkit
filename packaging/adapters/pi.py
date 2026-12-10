"""Pi Agent package adapter."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from packaging.adapters.base import BaseAdapter
from packaging.core import (
    AGENT_ROOTS,
    command_stem,
    package_identity,
    parse_frontmatter,
    plugin_source_dir,
    write_json,
)
class PiAdapter(BaseAdapter):
    agent = "pi"

    def sync(self, name: str) -> Path:
        target = self._prepare_target(name)
        for component in (
            "skills",
            "prompts",
            "scripts",
            "references",
            "assets",
            "extensions",
            "rules",
        ):
            path = target / component
            if path.exists():
                shutil.rmtree(path)
        agents = target / "AGENTS.md"
        if agents.exists():
            agents.unlink()

        self._copy_skills(name, target)
        self._copy_optional_dirs(name, target, ("scripts", "references", "assets"))

        commands = plugin_source_dir(name) / "commands"
        if commands.is_dir():
            prompts = self._reset_component(target, "prompts")
            for path in sorted(commands.glob("*.md")):
                meta, body = parse_frontmatter(path.read_text(encoding="utf-8"))
                title = meta.get("description") or meta.get("name") or command_stem(path)
                content = f"# {title}\n\n{body.lstrip()}"
                (prompts / f"{command_stem(path)}.md").write_text(content, encoding="utf-8")

        manifest = self._cursor_meta(name)
        identity = package_identity(name)
        package = {
            "name": f"@onions/{identity}",
            "version": manifest.get("version", "0.0.0"),
            "description": manifest.get("description")
            or manifest.get("displayName")
            or identity,
            "keywords": ["pi-package", "onions-plugins", identity],
            "license": manifest.get("license") or "MIT",
            "pi": {},
        }
        if (target / "skills").is_dir():
            package["pi"]["skills"] = ["./skills"]
        if (target / "prompts").is_dir():
            package["pi"]["prompts"] = ["./prompts/*.md"]
        write_json(target / "package.json", package)

        root = AGENT_ROOTS["pi"]
        root.mkdir(parents=True, exist_ok=True)
        readme = root / "README.md"
        if not readme.exists():
            readme.write_text(
                "# pi-plugins\n\n"
                "> 生成物，已入库。禁止手改。规范只改 `plugins/`，再 "
                "`python3 packaging/cli.py sync --agent pi`。见仓库根 `AGENTS.md`。\n\n"
                "Pi packages generated from `plugins/` via packaging CLI.\n"
                "Install example: `pi install ./pi-plugins/<plugin>`.\n",
                encoding="utf-8",
            )
        return target

    def validate(self, name: str) -> list[str]:
        target = self.target_dir(name)
        errors: list[str] = []
        pkg_path = target / "package.json"
        if not pkg_path.is_file():
            return [f"{pkg_path}: missing package.json"]
        try:
            package = json.loads(pkg_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            return [f"{pkg_path}: invalid JSON ({exc})"]
        keywords = package.get("keywords") or []
        if "pi-package" not in keywords:
            errors.append(f"{pkg_path}: keywords must include pi-package")
        pi = package.get("pi")
        if not isinstance(pi, dict):
            errors.append(f"{pkg_path}: missing pi manifest key")
        skills = target / "skills"
        if skills.is_dir() and not any(skills.rglob("SKILL.md")):
            errors.append(f"{skills}: no SKILL.md found")
        source_commands = plugin_source_dir(name) / "commands"
        if source_commands.is_dir() and any(source_commands.glob("*.md")):
            prompts = target / "prompts"
            if not prompts.is_dir():
                errors.append(f"{prompts}: missing prompts projected from commands")
            else:
                for path in source_commands.glob("*.md"):
                    expected = prompts / f"{command_stem(path)}.md"
                    if not expected.is_file():
                        errors.append(f"{expected}: missing projected prompt")
        if (target / ".cursor-plugin").exists():
            errors.append(f"{target}: must not contain .cursor-plugin")
        if "rules" in package:
            errors.append(f"{pkg_path}: Pi packages have no rules field")
        errors.extend(self._validate_skills_match_source(name, target))
        errors.extend(
            self._validate_no_hooks(target, pi if isinstance(pi, dict) else {})
        )
        return errors

    def _validate_no_hooks(self, target: Path, pi_manifest: dict) -> list[str]:
        errors: list[str] = []
        for forbidden in (
            target / "AGENTS.md",
            target / "extensions",
            target / "rules",
        ):
            if forbidden.exists():
                errors.append(
                    f"{forbidden}: Pi packages deliver rules as skills, not extensions"
                )
        if "extensions" in pi_manifest:
            errors.append(
                f"{target / 'package.json'}: pi.extensions is not used; rules are skills"
            )
        return errors
